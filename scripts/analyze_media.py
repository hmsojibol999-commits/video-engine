#!/usr/bin/env python3
"""Measure a media file with ffmpeg and numpy only (no AI): task 3 of audio-video-analysis.

Usage: python scripts/analyze_media.py <file> <outdir> [--frames 12]
Writes <outdir>/report.json, report.txt, spectrogram.jpg, wave.jpg and (video only) frames.jpg.
Every finding is a measurement with a time. Nothing here is guessed: a detector either saw it or did not.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

import sound_events
import voice_measures

SR = 48000
MAX_MINUTES = 20
SILENCE_DB, SILENCE_MIN = -40, 0.5       # quieter than this for at least this many seconds
LONG_SILENCE = 1.5                       # a silence this long in the middle is a finding
EDGE_SILENCE = 1.5                       # same for the start or end (a ~1 s speech tail is normal)
BLACK_MIN, FREEZE_MIN = 0.3, 1.0
FREEZE_NOISE = 0.0001                   # 0.001 flagged slow motion graphics on a real render as frozen
CLIP_LEVEL, CLIP_WINDOW, CLIP_HITS = 0.99, 0.1, 10   # samples >= 99% of full scale, hits per 0.1 s window
AV_MISMATCH = 0.15
JUMP_DB, JUMP_WINDOW, JUMP_FLOOR = 15.0, 0.5, -45.0   # level change between neighbouring 0.5 s windows; both must be louder than the floor (dBFS)
SCENE_SCORE = 0.3
DUP_DIFF = 0.15                          # mean gray difference (0-255, 160x90) under this = the same picture as the frame before
DUP_RUN_MIN = 0.25                       # a repeat this long (s) is listed; freezes of 1 s or more are reported as 'frozen' instead
LATE_RATIO, HITCH_RATIO = 1.5, 3.0       # frame gap vs the usual gap: late frame / a hitch worth a finding
SMOOTH_SIZE = (160, 90)
BLUR_RATIO = 0.25                        # detail under a quarter of the video's median
TRANS_WINDOW, TRANS_GAP, TRANS_SPAN = 0.4, 0.8, 0.4   # s: window that is averaged, minimum distance between two picks, sheet shows this much before/after
TRANS_MIN, TRANS_COUNT = 0.5, 4          # mean gray change per frame in the window under this = no real transition; at most this many are shown


def ffprobe(path):
    done = subprocess.run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)],
                          capture_output=True, text=True)
    if done.returncode:
        raise ValueError("not a readable audio or video file (damaged, or a web page instead of a media file?)")
    data = json.loads(done.stdout)
    info = {"duration": float(data["format"].get("duration") or 0), "audio": None, "video": None}
    for stream in data["streams"]:
        if stream["codec_type"] == "audio" and not info["audio"]:
            info["audio"] = {"codec": stream.get("codec_name"), "rate": int(stream.get("sample_rate", 0)),
                             "channels": stream.get("channels"), "duration": float(stream.get("duration") or 0)}
        if stream["codec_type"] == "video" and not info["video"] and stream.get("disposition", {}).get("attached_pic", 0) == 0:
            num, den = (stream.get("avg_frame_rate") or "0/1").split("/")
            info["video"] = {"codec": stream.get("codec_name"), "width": stream.get("width"), "height": stream.get("height"),
                             "fps": round(int(num) / int(den), 2) if int(den) else 0, "duration": float(stream.get("duration") or 0)}
    return info


def ff_log(path, audio=None, video=None):
    """Run one ffmpeg filter over the file and return its log text."""
    cmd = ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path)]
    cmd += ["-af", audio, "-vn"] if audio else ["-vf", video, "-an"]
    return subprocess.run(cmd + ["-f", "null", "-"], capture_output=True, text=True).stderr


def loudness(path):
    text = ff_log(path, audio="ebur128=peak=true")
    tail = text[text.rfind("Summary:"):]
    loud = re.search(r"I:\s+(-?[\d.]+) LUFS", tail)
    lra = re.search(r"LRA:\s+(-?[\d.]+) LU", tail)
    peak = re.search(r"Peak:\s+(-?[\d.]+) dBFS", tail)
    if not loud:
        return None
    return {"lufs": float(loud.group(1)), "range_lu": float(lra.group(1)) if lra else None,
            "true_peak_dbtp": float(peak.group(1)) if peak else None}


def silences(path, duration):
    text = ff_log(path, audio=f"silencedetect=noise={SILENCE_DB}dB:d={SILENCE_MIN}")
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", text)]
    ends = [float(x) for x in re.findall(r"silence_end: (-?[\d.]+)", text)]
    if len(starts) == len(ends) + 1:          # silence runs to the end of the file
        ends.append(duration)
    return [{"start": round(max(0.0, s), 2), "end": round(e, 2), "length": round(e - max(0.0, s), 2)} for s, e in zip(starts, ends)]


def frames_of(path, video):
    text = ff_log(path, video=video)
    return text


def black_spans(path, duration):
    text = frames_of(path, f"blackdetect=d={BLACK_MIN}:pix_th=0.05")
    spans = re.findall(r"black_start:(-?[\d.]+) black_end:(-?[\d.]+)", text)
    return [{"start": round(float(s), 2), "end": round(float(e), 2)} for s, e in spans]


def frozen_spans(path, duration):
    text = frames_of(path, f"freezedetect=n={FREEZE_NOISE}:d={FREEZE_MIN}")
    starts = [float(x) for x in re.findall(r"freeze_start: (-?[\d.]+)", text)]
    ends = [float(x) for x in re.findall(r"freeze_end: (-?[\d.]+)", text)]
    if len(starts) == len(ends) + 1:
        ends.append(duration)
    return [{"start": round(s, 2), "end": round(e, 2)} for s, e in zip(starts, ends)]


def scene_changes(path):
    text = frames_of(path, f"select='gt(scene,{SCENE_SCORE})',showinfo")
    return [round(float(t), 2) for t in re.findall(r"pts_time:([\d.]+)", text)]


def blurry_spans(path):
    """Frames (2 per second) with far less fine detail than is usual for this video. A plain picture looks the same, so it is only 'may be'."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-an", "-vf", "fps=2,scale=320:180,format=gray", "-f", "rawvideo", "-"],
                         capture_output=True, check=True).stdout
    count = len(raw) // (320 * 180)
    if count < 4:
        return []
    f = np.frombuffer(raw[:count * 320 * 180], np.uint8).reshape(count, 180, 320).astype(np.float32)
    lap = 4 * f[:, 1:-1, 1:-1] - f[:, :-2, 1:-1] - f[:, 2:, 1:-1] - f[:, 1:-1, :-2] - f[:, 1:-1, 2:]
    sharp = lap.var(axis=(1, 2))
    low = (sharp < BLUR_RATIO * float(np.median(sharp))) & (f.mean(axis=(1, 2)) > 20)   # black is reported as black
    spans, begin = [], None
    for i, is_low in enumerate(list(low) + [False]):
        if is_low and begin is None:
            begin = i
        if not is_low and begin is not None:
            if i - begin >= 2:
                spans.append({"start": begin / 2, "end": i / 2})
            begin = None
    return spans


def repeat_stats(diffs, fps):
    """diffs[i] = how much frame i+1 differs from frame i. Pure: runs of frames that look the same."""
    d = np.asarray(diffs, dtype=np.float64)
    if d.size < 2 or fps <= 0:
        return None
    same = d < DUP_DIFF
    runs, begin = [], None
    for i, is_same in enumerate(list(same) + [False]):
        if is_same and begin is None:
            begin = i
        if not is_same and begin is not None:
            runs.append({"start": round(begin / fps, 3), "end": round((i + 1) / fps, 3), "frames": i - begin})
            begin = None
    longest = max(runs, key=lambda r: r["frames"]) if runs else None
    return {"frames": int(d.size + 1), "repeat_ratio": round(float(same.mean()), 4),
            "longest_s": round(longest["end"] - longest["start"], 2) if longest else 0.0,
            "longest_at": longest["start"] if longest else None,
            "runs": [r for r in runs if r["end"] - r["start"] >= DUP_RUN_MIN]}


def jitter_stats(times):
    """Pure: spread of the time between frames (ms) and the frames that came late."""
    t = np.sort(np.asarray(times, dtype=np.float64))
    if t.size < 3:
        return None
    gaps = np.diff(t)
    median = float(np.median(gaps))
    if median <= 0:
        return None
    return {"median_ms": round(median * 1000, 2), "jitter_ms": round(float(gaps.std()) * 1000, 2),
            "max_ms": round(float(gaps.max()) * 1000, 1), "late": int((gaps > LATE_RATIO * median).sum()),
            "hitches": [round(float(x), 2) for x in t[1:][gaps > HITCH_RATIO * median][:10]]}


def frame_diffs(path):
    """Difference between neighbouring frames, every frame (no frame is added or dropped), read in chunks."""
    w, h = SMOOTH_SIZE
    size = w * h
    proc = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(path), "-an", "-fps_mode", "passthrough", "-vf", f"scale={w}:{h},format=gray",
                             "-f", "rawvideo", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    out, prev, buf = [], None, b""
    try:
        while True:
            chunk = proc.stdout.read(size * 300)
            if not chunk:
                break
            buf += chunk
            n = len(buf) // size
            if not n:
                continue
            frames = np.frombuffer(buf[:n * size], np.uint8).reshape(n, h, w).astype(np.float32)
            buf = buf[n * size:]
            if prev is not None:
                frames = np.concatenate([prev[None], frames])
            if len(frames) > 1:
                out.append(np.abs(np.diff(frames, axis=0)).mean(axis=(1, 2)))
            prev = frames[-1]
    finally:
        proc.stdout.close()
        proc.wait()
    return np.concatenate(out) if out else np.array([])


def frame_times(path):
    done = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "frame=best_effort_timestamp_time",
                           "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    times = []
    for line in done.stdout.split():
        try:
            times.append(float(line.strip(",")))
        except ValueError:
            pass
    return times


def smoothness(path, fps, diffs=None):
    """How smooth the picture moves: repeated frames and uneven frame times. Measured, not judged."""
    try:
        if diffs is None:
            diffs = frame_diffs(path)
        return {"repeat": repeat_stats(diffs, fps), "timing": jitter_stats(frame_times(path))}
    except Exception as error:  # reported as not run, never as 'smooth'
        return {"error": f"{type(error).__name__}: {error}"[:200]}


def shift_smooth(smooth, off):
    out = dict(smooth)
    if out.get("repeat"):
        rep = dict(out["repeat"])
        rep["runs"] = [dict(r, start=round(r["start"] + off, 2), end=round(r["end"] + off, 2)) for r in rep["runs"]]
        if rep.get("longest_at") is not None:
            rep["longest_at"] = round(rep["longest_at"] + off, 2)
        out["repeat"] = rep
    if out.get("timing"):
        out["timing"] = dict(out["timing"], hitches=[round(t + off, 2) for t in out["timing"]["hitches"]])
    return out


def transition_peaks(diffs, fps, count=TRANS_COUNT):
    """Pure: where the picture changes most (hard cuts AND crossfades). diffs[i] = how much frame i+1 differs from frame i.
    Averages the change over TRANS_WINDOW, takes the biggest windows at least TRANS_GAP apart, refines each to its biggest frame step."""
    d = np.asarray(diffs, dtype=np.float64)
    if fps <= 0 or d.size < 2:
        return []
    w = max(1, int(round(TRANS_WINDOW * fps)))
    if d.size < w:
        return []
    s = np.convolve(d, np.ones(w), mode="valid") / w          # s[j] = mean of d[j:j+w]
    floor = max(TRANS_MIN, 3 * float(np.median(s)))
    gap = max(1, int(round(TRANS_GAP * fps)))
    picks = []
    for _ in range(count):
        j = int(np.argmax(s))
        if s[j] < floor:
            break
        k = j + int(np.argmax(d[j:j + w]))
        picks.append({"t": round((k + 1) / fps, 2), "score": round(float(s[j]), 2)})
        s[max(0, j - gap):j + gap + 1] = -1.0
    return sorted(picks, key=lambda x: x["t"])


def transition_sheet(path, outdir, transitions, off):
    """One row per transition: 5 pictures 0.2 s apart, from TRANS_SPAN before to TRANS_SPAN after. Times in transitions are seconds in the whole file."""
    rows = []
    for i, tr in enumerate(transitions[:TRANS_COUNT]):
        start = max(0.0, tr["t"] - off - TRANS_SPAN)
        row = outdir / f"t_{i}.jpg"
        label = f"drawtext=text='from {start + off:.2f} s, 0.2 s steps':x=6:y=6:fontsize=18:fontcolor=white:box=1:boxcolor=black@0.6,"
        for extra in (label, ""):
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{start:.2f}", "-i", str(path), "-t", f"{2 * TRANS_SPAN + 0.01:.2f}",
                            "-vf", f"fps=5,scale=256:-2,{extra}tile=5x1:padding=4:color=white", "-frames:v", "1", str(row)])
            if row.exists():
                rows.append(row)
                break
    if not rows:
        return None
    sheet = outdir / "transitions.jpg"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(outdir / "t_%d.jpg"), "-vf", f"tile=1x{len(rows)}:padding=4:color=white", "-frames:v", "1", str(sheet)])
    for row in rows:
        row.unlink()
    return sheet.name if sheet.exists() else None


def sound_bounds(silence, start, end):
    """First and last moment that is not silent."""
    a, b = start, end
    for s in silence:
        if s["start"] <= start + 0.05:
            a = s["end"]
        if s["end"] >= end - 0.05:
            b = s["start"]
    return (round(a, 2), round(b, 2)) if b > a else None


def problem_sheet(path, outdir, report):
    """One picture from the middle of each picture problem (up to 6)."""
    off = report.get("offset", 0.0)
    times = [round((f["start"] + f["end"]) / 2, 2) for f in report["findings"] if f["kind"] in ("black", "frozen", "blurry")][:6]
    made = []
    for t in times:
        shot = outdir / f"p_{len(made)}.jpg"
        label = f",drawtext=text='{t} s':x=6:y=6:fontsize=20:fontcolor=white:box=1:boxcolor=black@0.6"
        for extra in (label, ""):
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t - off:.2f}", "-i", str(path), "-frames:v", "1", "-vf", f"scale=320:180{extra}", str(shot)])
            if shot.exists():
                made.append(shot)
                break
    if not made:
        return None
    sheet = outdir / "problems.jpg"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(outdir / "p_%d.jpg"), "-vf", f"tile=3x{(len(made) + 2) // 3}:padding=4:color=white", "-frames:v", "1", str(sheet)])
    for shot in made:
        shot.unlink()
    return sheet.name if sheet.exists() else None


def decode(path, rate=SR):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-f", "s16le", "-ac", "1", "-ar", str(rate), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16)


def clipping(samples):
    """Where samples sit at full scale. Windows of 0.1 s with many hits are merged into spans."""
    if samples.size == 0:
        return {"peak_dbfs": None, "clipped_samples": 0, "spans": []}
    absolute = np.abs(samples.astype(np.int32))
    peak = int(absolute.max())
    hot = absolute >= CLIP_LEVEL * 32767
    size = int(CLIP_WINDOW * SR)
    count = (hot.size // size) * size
    per_window = hot[:count].reshape(-1, size).sum(axis=1) if count else np.array([])
    spans, begin = [], None
    for i, n in enumerate(per_window):
        if n >= CLIP_HITS and begin is None:
            begin = i
        if n < CLIP_HITS and begin is not None:
            spans.append((begin, i))
            begin = None
    if begin is not None:
        spans.append((begin, len(per_window)))
    return {"peak_dbfs": round(20 * np.log10(max(peak, 1) / 32768), 2), "clipped_samples": int(hot.sum()),
            "spans": [{"start": round(a * CLIP_WINDOW, 2), "end": round(b * CLIP_WINDOW, 2)} for a, b in spans]}


def volume_jumps(samples, rate=SR):
    """Sudden level changes (task 37): RMS of 0.5 s windows; a change of 15 dB or more between two neighbours that are both
    audible. Sound to silence is not a jump (silence has its own finding). A sound effect on a quiet bed can be the cause: look."""
    size = int(JUMP_WINDOW * rate)
    count = samples.size // size
    if count < 2:
        return []
    x = samples[:count * size].astype(np.float64) / 32768
    db = 20 * np.log10(np.maximum(np.sqrt((x.reshape(count, size) ** 2).mean(axis=1)), 1e-6))
    out = []
    for i in range(1, count):
        if db[i] > JUMP_FLOOR and db[i - 1] > JUMP_FLOOR and abs(db[i] - db[i - 1]) >= JUMP_DB:
            out.append({"start": round((i - 0.5) * JUMP_WINDOW, 2), "end": round((i + 0.5) * JUMP_WINDOW, 2), "change_db": round(float(db[i] - db[i - 1]), 1)})
    return out


def images(path, outdir, info, frames):
    made = []
    if info["audio"]:
        spec, wave = outdir / "spectrogram.jpg", outdir / "wave.jpg"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(path), "-lavfi",
                        "showspectrumpic=s=1200x420:legend=1:scale=log:color=intensity", "-frames:v", "1", "-q:v", "3", str(spec)])
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(path), "-lavfi",
                        "showwavespic=s=1200x240:colors=#4aa3ff", "-frames:v", "1", "-q:v", "3", str(wave)])
        made += [p.name for p in (spec, wave) if p.exists()]
    if info["video"] and info["duration"] > 0:
        sheet = outdir / "frames.jpg"
        cols = 4 if frames > 6 else 3
        rows = (frames + cols - 1) // cols
        rate = f"{frames / info['duration']:.5f}"
        label = "drawtext=text='%{pts\\:hms}':x=6:y=6:fontsize=20:fontcolor=white:box=1:boxcolor=black@0.6,"
        for use_label in (True, False):
            vf = f"fps={rate},scale=320:-2,{label if use_label else ''}tile={cols}x{rows}:padding=4:color=white"
            done = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(path), "-vf", vf, "-frames:v", "1", "-q:v", "4", str(sheet)])
            if done.returncode == 0 and sheet.exists():
                break
        if sheet.exists():
            made.append(sheet.name)
    return made


def findings_of(report):
    found = []
    off = report.get("offset", 0.0)       # zoom: times are seconds in the whole file, so the file's edges are not this part's edges
    info, loud = report["probe"], report["loudness"]
    dur = info["duration"]
    for s in report["silence"]:
        if not off and s["start"] <= 0.05 and s["length"] >= EDGE_SILENCE:
            found.append({"kind": "silence_at_start", "start": s["start"], "end": s["end"], "text": f"silence at the start, {s['length']} s"})
        elif not off and s["end"] >= dur - 0.05 and s["length"] >= EDGE_SILENCE:
            found.append({"kind": "silence_at_end", "start": s["start"], "end": s["end"], "text": f"silence at the end, {s['length']} s"})
        elif s["length"] >= LONG_SILENCE and (off or (s["start"] > 0.05 and s["end"] < dur - 0.05)):
            found.append({"kind": "long_silence", "start": s["start"], "end": s["end"], "text": f"silence {s['start']}-{s['end']} s ({s['length']} s)"})
    for c in report["clipping"]["spans"]:
        found.append({"kind": "clipping", "start": c["start"], "end": c["end"], "text": f"samples at full scale {c['start']}-{c['end']} s"})
    for j in report.get("jumps", []):
        found.append({"kind": "volume_jump", "start": j["start"], "end": j["end"],
                      "text": f"sudden level change {j['change_db']:+} dB at {j['start']}-{j['end']} s (a sound effect may be the cause)"})
    for b in report["black"]:
        found.append({"kind": "black", "start": b["start"], "end": b["end"], "text": f"black picture {b['start']}-{b['end']} s"})
    for f in report["frozen"]:
        if any(f["start"] >= b["start"] - 0.1 and f["end"] <= b["end"] + 0.1 for b in report["black"]):
            continue                      # a black picture is also still: report it once, as black
        found.append({"kind": "frozen", "start": f["start"], "end": f["end"], "text": f"picture does not change {f['start']}-{f['end']} s"})
    for b in report.get("blurry", []):
        found.append({"kind": "blurry", "start": b["start"], "end": b["end"], "text": f"picture may be blurry or plain {b['start']}-{b['end']} s (UNSURE: far less detail than the rest)"})
    smooth = report.get("smooth") or {}
    for r in (smooth.get("repeat") or {}).get("runs", []):
        if any(r["start"] >= f["start"] - 0.1 and r["end"] <= f["end"] + 0.1 for f in report["frozen"] + report["black"]):
            continue                      # already reported as frozen or black
        found.append({"kind": "repeated_frames", "start": r["start"], "end": r["end"],
                      "text": f"same picture for {r['frames']} frames in a row {r['start']}-{r['end']} s (UNSURE: a slow animation looks like this too)"})
    timing = smooth.get("timing")
    if timing and timing["hitches"]:
        found.append({"kind": "frame_hitch", "start": timing["hitches"][0], "end": timing["hitches"][-1],
                      "text": f"frame timing hitch at {', '.join(str(t) for t in timing['hitches'][:5])} s (longest gap {timing['max_ms']} ms, usual {timing['median_ms']} ms)"})
    for b in report["black"]:
        heard = sound_bounds(report["silence"], off, off + dur) if info["audio"] else None
        if heard and min(b["end"], heard[1]) - max(b["start"], heard[0]) >= BLACK_MIN:
            found.append({"kind": "sound_on_black", "start": b["start"], "end": b["end"], "text": f"sound plays over black picture {b['start']}-{b['end']} s"})
    if info["audio"] and info["video"] and abs(info["audio"]["duration"] - info["video"]["duration"]) > AV_MISMATCH:
        found.append({"kind": "av_length", "start": off, "end": off + dur,
                      "text": f"audio {info['audio']['duration']:.2f} s but video {info['video']['duration']:.2f} s"})
    if loud:
        notes = []
        if loud["lufs"] > -14:
            notes.append("loud")
        if loud["lufs"] < -19:
            notes.append("quiet")
        if loud["true_peak_dbtp"] is not None and loud["true_peak_dbtp"] > -1:
            notes.append("true peak above -1 dBTP")
        if notes:
            found.append({"kind": "level", "start": off, "end": off + dur, "text": ", ".join(notes) + f" ({loud['lufs']} LUFS)"})
    return sorted(found, key=lambda f: (f["start"], f["kind"]))


def timeline_of(report):
    """Task 13: one list of spans that joins loudness, silence, clipping, sound tags and picture problems.
    Each second is described, then neighbouring seconds with the same description become one span."""
    dur = report["probe"]["duration"]
    has_audio = bool(report["probe"]["audio"])
    off = report.get("offset", 0.0)
    energy = {int(round(e["t"] - off)): e["db"] for e in (report.get("voice") or {}).get("energy", [])}
    clip = (report.get("clipping") or {}).get("spans", [])

    def covered(spans, a, b):
        return sum(max(0.0, min(s["end"], b) - max(s["start"], a)) for s in spans) >= 0.5 * (b - a)

    spans = []
    for sec in range(int(-(-dur // 1))):
        a, b = off + sec, off + min(sec + 1.0, dur)
        if b - a < 0.25:                  # a short tail joins the span before it
            if spans:
                spans[-1]["end"] = round(b, 2)
            continue
        db = energy.get(sec)
        audio = None
        if has_audio:
            audio = "silent" if covered(report["silence"], a, b) or (db is not None and db <= -40) else "sound"
        tags = sorted({e["tag"] + ("?" if e["unsure"] else "") for e in report.get("sounds", []) if e["start"] < b and e["end"] > a})
        picture = [k for k in ("black", "frozen", "blurry") if covered(report.get(k, []), a, b)]
        key = (audio, tuple(tags), tuple(picture), bool(clip) and covered(clip, a, b))
        if spans and spans[-1]["key"] == key:
            spans[-1]["end"] = round(b, 2)
            if db is not None:
                spans[-1]["dbs"].append(db)
        else:
            spans.append({"key": key, "start": round(a, 2), "end": round(b, 2), "dbs": [] if db is None else [db]})
    return [{"start": s["start"], "end": s["end"], "db": round(sum(s["dbs"]) / len(s["dbs"]), 1) if s["dbs"] else None,
             "audio": s["key"][0], "sounds": list(s["key"][1]), "picture": list(s["key"][2]), "clipping": s["key"][3]} for s in spans]


def text_of(report):
    info, loud, clip = report["probe"], report["loudness"], report["clipping"]
    lines = [f"file: {Path(report['file']).name} | {info['duration']:.2f} s"]
    if report.get("zoom"):
        off = report.get("offset", 0.0)
        lines.append(f"ZOOM: only {off:.2f}-{off + info['duration']:.2f} s of the file. Times are seconds in the whole file; only the picture images count from {off:.2f}.")
    if info["audio"]:
        lines.append(f"audio: {info['audio']['codec']} {info['audio']['rate']} Hz, {info['audio']['channels']} ch")
    if info["video"]:
        v = info["video"]
        lines.append(f"video: {v['codec']} {v['width']}x{v['height']} {v['fps']} fps")
    if loud:
        lines.append(f"loudness: {loud['lufs']} LUFS, range {loud['range_lu']} LU, true peak {loud['true_peak_dbtp']} dBTP")
    lines.append(f"sample peak: {clip['peak_dbfs']} dBFS, {clip['clipped_samples']} samples at full scale")
    lines.append(f"silences of {SILENCE_MIN} s or more: {len(report['silence'])}")
    if info["video"]:
        cuts = report.get("scenes", [])
        lines.append(f"scene changes: {len(cuts)}" + (" at " + ", ".join(f"{t}" for t in cuts[:20]) + " s" if cuts else ""))
        if info["audio"]:
            off = report.get("offset", 0.0)
            heard = sound_bounds(report["silence"], off, off + info["duration"])
            lines.append(f"sound {heard[0]}-{heard[1]} s, picture {off:.2f}-{off + info['video']['duration']:.2f} s" if heard else "sound: silent all through")
    if report.get("transitions"):
        lines.append("biggest picture changes (cuts and fades) at " + ", ".join(f"{t['t']}" for t in report["transitions"]) + " s: see transitions.jpg (5 pictures per row, 0.2 s apart)")
    smooth = report.get("smooth")
    if smooth and smooth.get("error"):
        lines.append(f"smoothness: not checked ({smooth['error']})")
    elif smooth:
        rep, tim = smooth.get("repeat"), smooth.get("timing")
        if rep:
            lines.append(f"smoothness: {rep['repeat_ratio'] * 100:.1f}% of {rep['frames']} frames repeat the one before; longest repeat {rep['longest_s']} s"
                         + (f" at {rep['longest_at']} s" if rep["longest_at"] is not None else ""))
        if tim:
            lines.append(f"frame timing: usual {tim['median_ms']} ms, jitter {tim['jitter_ms']} ms, longest gap {tim['max_ms']} ms, {tim['late']} late frames")
    if report.get("voice"):
        lines.append(voice_measures.text_of(report["voice"]))
    if "sounds" in report:
        lines.append(sound_events.text_of(report["sounds"]))
    elif report.get("sounds_error"):
        lines.append(f"sounds: not checked ({report['sounds_error']})")
    lines.append("FINDINGS:" if report["findings"] else "FINDINGS: none")
    lines += [f"- {f['text']}" for f in report["findings"]]
    lines.append("images: " + ", ".join(report["images"]))
    return "\n".join(lines)


def analyze(path, outdir, frames=12, offset=0.0, zoom=False):
    outdir.mkdir(parents=True, exist_ok=True)
    info = ffprobe(path)
    if not info["audio"] and (not info["video"] or info["duration"] < 0.1):
        raise ValueError("not an audio or video file (no sound and no moving picture)")
    if info["duration"] > MAX_MINUTES * 60:
        raise ValueError(f"file is {info['duration'] / 60:.1f} min; limit is {MAX_MINUTES} min. Cut it or analyze a part.")
    dur = info["duration"]
    report = {"file": str(path), "probe": info, "loudness": None, "silence": [], "clipping": None, "black": [], "frozen": [], "blurry": [], "scenes": []}
    if info["audio"]:
        report["loudness"] = loudness(path)
        report["silence"] = silences(path, dur)
        samples = decode(path)
        report["clipping"] = clipping(samples)
        report["jumps"] = volume_jumps(samples)
        low = decode(path, voice_measures.SR).astype(np.float32) / 32768
        report["voice"] = voice_measures.measure(low, offset)
        try:
            report["sounds"] = sound_events.detect(low, offset)
        except Exception as error:  # reported as not run, never as 'nothing found'
            report["sounds_error"] = f"{type(error).__name__}: {error}"[:200]
    else:
        report["clipping"] = clipping(np.array([], np.int16))
        report["jumps"] = []
    if info["video"]:
        report["black"] = black_spans(path, dur)
        report["frozen"] = frozen_spans(path, dur)
        report["blurry"] = blurry_spans(path)
        report["scenes"] = scene_changes(path)
        try:
            diffs = frame_diffs(path)
        except Exception:                     # smoothness() tries again and reports the error
            diffs = None
        report["smooth"] = smoothness(path, info["video"]["fps"], diffs)
        report["transitions"] = [dict(t, t=round(t["t"] + offset, 2)) for t in transition_peaks(diffs, info["video"]["fps"])] if diffs is not None else []
    report["offset"], report["zoom"] = offset, zoom
    if offset:                                # a cut part: show every time as seconds in the whole file
        report["scenes"] = [round(t + offset, 2) for t in report["scenes"]]
        for key in ("silence", "black", "frozen", "blurry"):
            report[key] = [dict(s, start=round(s["start"] + offset, 2), end=round(s["end"] + offset, 2)) for s in report[key]]
        report["clipping"]["spans"] = [dict(s, start=round(s["start"] + offset, 2), end=round(s["end"] + offset, 2)) for s in report["clipping"]["spans"]]
    if offset:
        report["jumps"] = [dict(j, start=round(j["start"] + offset, 2), end=round(j["end"] + offset, 2)) for j in report.get("jumps", [])]
    if offset and report.get("smooth"):
        report["smooth"] = shift_smooth(report["smooth"], offset)
    report["images"] = images(path, outdir, info, frames)
    report["findings"] = findings_of(report)
    sheet = problem_sheet(path, outdir, report) if info["video"] else None
    if sheet:
        report["images"].append(sheet)
    if info["video"] and report.get("transitions"):
        tsheet = transition_sheet(path, outdir, report["transitions"], offset)
        if tsheet:
            report["images"].append(tsheet)
    report["timeline"] = timeline_of(report)
    (outdir / "report.json").write_text(json.dumps(report, indent=1))
    text = text_of(report)
    (outdir / "report.txt").write_text(text)
    return report, text


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("file")
    parser.add_argument("outdir")
    parser.add_argument("--frames", type=int, default=12)
    args = parser.parse_args()
    _, summary = analyze(Path(args.file), Path(args.outdir), args.frames)
    print(summary)
