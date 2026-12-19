#!/usr/bin/env python3
"""Make test media with KNOWN faults for the audio/video checker (task 2 of audio-video-analysis).

No AI listens here: speech comes from edge-tts with its own word times, faults are added with numpy and ffmpeg,
so the right answer is known. Writes <outdir>/*.mp4, clean.mp3 and answers.json (all times in seconds of that file).
Then it checks each fault with plain ffmpeg detectors, to prove the fixture really holds it.

Usage: python scripts/make_fixtures.py <outdir>
"""
import asyncio
import json
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

SR = 48000
FPS = 25
VOICE = "en-US-AriaNeural"
SCRIPT = ("Good morning everyone. Today we will look at how a simple habit can change your week. "
          "First, write down three small goals. Second, finish the easiest one before lunch. "
          "Third, celebrate it, even if it feels silly. Small wins add up faster than most people expect.")
SILENCE_S = 3.0
CLIP_AT, CLIP_LEN, CLIP_DB = 5.0, 2.0, 20.0
BLACK = (3.0, 5.0)
FREEZE = (6.0, 8.5)
TOLERANCE = 0.3
FADE = int(0.005 * SR)


def run(cmd):
    return subprocess.run(cmd, check=True, capture_output=True)


def s2i(t):
    return int(round(t * SR))


async def speak(text, mp3):
    """Save speech to mp3 and return the word times edge-tts reports."""
    import edge_tts
    for attempt in range(3):
        try:
            words = []
            talker = edge_tts.Communicate(text, VOICE, boundary="WordBoundary")
            with open(mp3, "wb") as out:
                async for chunk in talker.stream():
                    if chunk["type"] == "audio":
                        out.write(chunk["data"])
                    elif chunk["type"] == "WordBoundary":
                        start = chunk["offset"] / 1e7
                        words.append({"text": chunk["text"], "start": start, "end": start + chunk["duration"] / 1e7})
            return words
        except Exception as error:
            print(f"edge-tts attempt {attempt + 1} failed: {error}", flush=True)
            if attempt == 2:
                raise
            await asyncio.sleep(2)


def load(path):
    raw = run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"]).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32)


def scale_to_peak(a, db):
    return a * (32767 * 10 ** (db / 20) / max(1.0, float(np.abs(a).max())))


def trim(a, floor=300):
    idx = np.where(np.abs(a) > floor)[0]
    return a[idx[0]:idx[-1] + 1] if len(idx) else a


def fade(a, out):
    a = a.copy()
    n = min(FADE, len(a))
    if n:
        if out:
            a[-n:] *= np.linspace(1, 0, n)
        else:
            a[:n] *= np.linspace(0, 1, n)
    return a


def splice(a, t0, t1, middle=None):
    """Remove [t0, t1) and put `middle` there (nothing = close the gap). Short fades avoid clicks."""
    parts = [fade(a[:s2i(t0)], True)]
    if middle is not None:
        parts.append(middle)
    parts.append(fade(a[s2i(t1):], False))
    return np.concatenate(parts)


def save_wav(path, a):
    pcm = np.clip(np.round(a), -32768, 32767).astype(np.int16)
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(SR)
        handle.writeframes(pcm.tobytes())


def make_mp4(out, audio, vf=None, graph=None):
    wav = out.with_suffix(".wav")
    save_wav(wav, audio)
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
           f"testsrc2=size=640x360:rate={FPS}:duration={len(audio) / SR:.3f}", "-i", str(wav)]
    if vf:
        cmd += ["-vf", vf]
    if graph:
        cmd += ["-filter_complex", graph, "-map", "[v]", "-map", "1:a"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
            "-shortest", str(out)]
    run(cmd)
    wav.unlink()


def find(words, text):
    hits = [w for w in words if w["text"].strip(".,!?;:").lower() == text]
    if len(hits) != 1:
        raise SystemExit(f"expected exactly one '{text}' in the speech, found {len(hits)}")
    return hits[0]


async def build(outdir):
    outdir.mkdir(parents=True, exist_ok=True)
    work = outdir / "_work"
    work.mkdir(exist_ok=True)
    words = await speak(SCRIPT, work / "base.mp3")
    base = scale_to_peak(load(work / "base.mp3"), -6)
    peak = float(np.abs(base).max())
    if len(base) / SR < 11:
        raise SystemExit("base speech shorter than 11 s; fixed fault times would not fit")

    async def clip_of(text):
        await speak(text, work / "x.mp3")
        return scale_to_peak(trim(load(work / "x.mp3")), -6) * (peak / (32767 * 10 ** (-6 / 20)))

    really = np.concatenate([await clip_of("really"), np.zeros(s2i(0.08), np.float32)])
    hardest = await clip_of("hardest")

    simple, habit, easiest, everyone = (find(words, w) for w in ("simple", "habit", "easiest", "everyone"))
    files = {}

    make_mp4(outdir / "clean.mp4", base)
    files["clean.mp4"] = {"faults": []}
    save_wav(work / "clean.wav", base)
    run(["ffmpeg", "-y", "-v", "error", "-i", str(work / "clean.wav"), "-c:a", "libmp3lame", "-q:a", "4",
         str(outdir / "clean.mp3")])
    files["clean.mp3"] = {"faults": []}

    a = splice(base, simple["start"], simple["end"])
    make_mp4(outdir / "missing_word.mp4", a)
    files["missing_word.mp4"] = {"faults": [{"type": "missing_word", "script_word": "simple", "at": round(simple["start"], 2)}]}

    cut_at = habit["start"] + 0.45 * (habit["end"] - habit["start"])
    a = splice(base, cut_at, habit["end"])
    make_mp4(outdir / "cut_word.mp4", a)
    files["cut_word.mp4"] = {"faults": [{"type": "cut_word", "script_word": "habit", "at": round(cut_at, 2)}]}

    a = splice(base, easiest["start"], easiest["start"], really)
    make_mp4(outdir / "extra_word.mp4", a)
    files["extra_word.mp4"] = {"faults": [{"type": "extra_word", "heard_word": "really", "start": round(easiest["start"], 2),
                                           "end": round(easiest["start"] + len(really) / SR, 2)}]}

    a = splice(base, easiest["start"], easiest["end"], hardest)
    make_mp4(outdir / "changed_word.mp4", a)
    files["changed_word.mp4"] = {"faults": [{"type": "changed_word", "script_word": "easiest", "heard_word": "hardest",
                                             "start": round(easiest["start"], 2), "end": round(easiest["start"] + len(hardest) / SR, 2)}]}

    a = splice(base, everyone["end"], everyone["end"], np.zeros(s2i(SILENCE_S), np.float32))
    make_mp4(outdir / "long_silence.mp4", a)
    files["long_silence.mp4"] = {"faults": [{"type": "silence", "start": round(everyone["end"], 2),
                                             "end": round(everyone["end"] + SILENCE_S, 2)}]}

    a = base.copy()
    i0, i1 = s2i(CLIP_AT), s2i(CLIP_AT + CLIP_LEN)
    a[i0:i1] = np.clip(a[i0:i1] * 10 ** (CLIP_DB / 20), -32767, 32767)
    clipped_samples = int((np.abs(np.round(a)) >= 32767).sum())
    make_mp4(outdir / "clipping.mp4", a)
    files["clipping.mp4"] = {"faults": [{"type": "clipping", "start": CLIP_AT, "end": CLIP_AT + CLIP_LEN}]}

    make_mp4(outdir / "black_part.mp4", base,
             vf=f"drawbox=x=0:y=0:w=iw:h=ih:color=black@1:t=fill:enable='between(t,{BLACK[0]},{BLACK[1]})'")
    files["black_part.mp4"] = {"faults": [{"type": "black", "start": BLACK[0], "end": BLACK[1]}]}

    first, last = int(FREEZE[0] * FPS), int(FREEZE[1] * FPS)
    make_mp4(outdir / "frozen_frame.mp4", base,
             graph=f"[0:v]split[a][b];[a][b]freezeframes=first={first}:last={last}:replace={first}[v]")
    files["frozen_frame.mp4"] = {"faults": [{"type": "frozen", "start": FREEZE[0], "end": FREEZE[1]}]}

    for leftover in work.iterdir():
        leftover.unlink()
    work.rmdir()
    answers = {"script": SCRIPT, "voice": VOICE, "tolerance_s": TOLERANCE,
               "base_words": [{"text": w["text"], "start": round(w["start"], 2), "end": round(w["end"], 2)} for w in words],
               "clipped_samples_in_clipping_mp4": clipped_samples, "files": files}
    (outdir / "answers.json").write_text(json.dumps(answers, indent=1))
    return answers


def ffmpeg_text(path, audio=None, video=None):
    cmd = ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path)]
    cmd += ["-af", audio, "-vn"] if audio else ["-vf", video, "-an"]
    return subprocess.run(cmd + ["-f", "null", "-"], capture_output=True, text=True).stderr


def spans(starts, ends):
    return [(float(s), float(e)) for s, e in zip(starts, ends)]


def verify(outdir, answers):
    """Check every fault with a plain ffmpeg detector. Returns the number of mismatches."""
    bad = 0
    for name, info in answers["files"].items():
        if name.endswith(".mp3"):
            continue
        path = outdir / name
        text = ffmpeg_text(path, audio="silencedetect=noise=-40dB:d=1.5")
        silence = spans(re.findall(r"silence_start: ([\d.]+)", text), re.findall(r"silence_end: ([\d.]+)", text))
        text = ffmpeg_text(path, video="blackdetect=d=1.0:pix_th=0.05")
        black = spans(re.findall(r"black_start:([\d.]+)", text), re.findall(r"black_end:([\d.]+)", text))
        text = ffmpeg_text(path, video="freezedetect=n=0.001:d=1.5")
        frozen = spans(re.findall(r"freeze_start: ([\d.]+)", text), re.findall(r"freeze_end: ([\d.]+)", text))
        # a black picture is also a still picture: a freeze inside a black span is the same fault, not a second one
        frozen_shown = frozen
        frozen = [(a, b) for a, b in frozen if not any(a >= x - TOLERANCE and b <= y + TOLERANCE for x, y in black)]
        found = {"silence": silence, "black": black, "frozen": frozen}
        expected = {f["type"]: (f["start"], f["end"]) for f in info["faults"] if f["type"] in found}
        problems = []
        for kind, spanlist in found.items():
            if kind in expected:
                s, e = expected[kind]
                if not any(abs(a - s) <= TOLERANCE and abs(b - e) <= TOLERANCE for a, b in spanlist):
                    problems.append(f"{kind} expected {s}-{e}, detector saw {spanlist}")
            elif spanlist:
                problems.append(f"unexpected {kind} {spanlist}")
        print(f"{'OK ' if not problems else 'BAD'} {name}: silence={silence} black={black} frozen={frozen}" + (" | " + "; ".join(problems) if problems else ""))
        bad += len(problems)
    clipped = answers["clipped_samples_in_clipping_mp4"]
    print(f"{'OK ' if clipped > 500 else 'BAD'} clipping.mp4: {clipped} samples sit at full scale before encoding")
    return bad + (0 if clipped > 500 else 1)


if __name__ == "__main__":
    target = Path(sys.argv[1] if len(sys.argv) > 1 else "fixtures")
    result = asyncio.run(build(target))
    print(f"base speech: {result['base_words'][-1]['end']:.1f} s, {len(result['base_words'])} words, files: {sorted(result['files'])}")
    sys.exit(1 if verify(target, result) else 0)
