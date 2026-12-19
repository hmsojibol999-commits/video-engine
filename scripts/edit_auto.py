#!/usr/bin/env python3
"""Automatic edits (project capcut-upgrade). Runs in the render image.

  edit_auto.py autocut  VIDEO OUT.mp4 [--db -35] [--min 0.5] [--size 1080x1920] [--preview]     remove silent parts
  edit_auto.py beatsync MUSIC OUT.mp4 SOURCE... [--every 2] [--dur 30] [--size] [--preview]      cut pictures/videos on the beat
  edit_auto.py rmbg     VIDEO OUT.webm [--max 10]      cut the subject out of every frame (alpha video; needs rembg, slow on CPU)
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def run(cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if r.returncode:
        sys.exit("auto edit failed: " + (r.stderr or r.stdout).strip()[-500:])
    return r


def duration(path):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]).stdout.strip() or 0)


def render(plan, mediadir, out, preview, tmp):
    file = Path(tmp) / "plan.json"
    file.write_text(json.dumps(plan), encoding="utf-8")
    r = run([sys.executable, HERE / "edit_run.py", file, mediadir, out] + (["--preview"] if preview else []))
    print(r.stdout.strip().splitlines()[-1])


def speech_parts(path, db, min_silence, pad=0.1):
    total = duration(path)
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vn", "-af", f"silencedetect=noise={db}dB:d={min_silence}", "-f", "null", "-"])
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: (-?[\d.]+)", r.stderr)]
    ends += [total] * (len(starts) - len(ends))
    keep, pos = [], 0.0
    for s, e in zip(starts, ends):
        if s + pad - pos > 0.15:
            keep.append((pos, min(s + pad, total)))
        pos = max(e - pad, pos)
    if total - pos > 0.15:
        keep.append((pos, total))
    return keep, total


def autocut(args, tmp):
    src = Path(args.video).resolve()
    keep, total = speech_parts(src, args.db, args.min)
    if not keep:
        sys.exit("auto edit failed: everything is silent at this level")
    if len(keep) > 80:
        sys.exit(f"auto edit failed: {len(keep)} parts; raise --min or lower --db")
    w, h = (int(x) for x in args.size.split("x"))
    plan = {"v": 1, "size": [w, h], "media": {"a": src.name}, "clips": [{"src": "a", "in": round(a, 3), "out": round(b, 3)} for a, b in keep]}
    render(plan, src.parent, Path(args.out).resolve(), args.preview, tmp)
    print(f"mapped {len(keep)} parts, {total:.2f}s -> {sum(b - a for a, b in keep):.2f}s")


def beats(path):
    """(beat times, bpm) from the loudness rises of the music."""
    import numpy as np
    rate, hop = 22050, 256
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(rate), "-f", "f32le", "-"], capture_output=True)
    x = np.frombuffer(r.stdout, dtype=np.float32)
    if len(x) < rate * 2:
        sys.exit("auto edit failed: the music is shorter than 2 s or unreadable")
    n = (len(x) - 1024) // hop
    window = np.hanning(1024)
    spec = np.log1p(10 * np.abs(np.fft.rfft(np.stack([x[i * hop:i * hop + 1024] * window for i in range(n)]), axis=1)))
    flux = np.maximum(np.diff(spec, axis=0, prepend=spec[:1]), 0).sum(axis=1)
    flux = np.maximum(flux - flux.mean(), 0)
    fr = rate / hop
    lags = np.arange(int(fr * 60 / 180), int(fr * 60 / 70) + 1)
    score = np.array([np.dot(flux[l:], flux[:-l]) / (len(flux) - l) for l in lags])
    lag = float(lags[score.argmax()])
    best = None
    for period in np.arange(lag - 1, lag + 1.01, 0.05):
        for phase in np.arange(0, period, 1.0):
            idx = np.round(np.arange(phase, len(flux) - 1, period)).astype(int)
            v = flux[idx].mean()
            if best is None or v > best[0]:
                best = (v, period, phase)
    _, period, phase = best
    times = [(i * hop + 512) / rate for i in np.arange(phase, len(flux), period)]
    return times, 60 * fr / period


def beatsync(args, tmp):
    music = Path(args.music).resolve()
    sources = [Path(s).resolve() for s in args.sources]
    if not sources or any(s.parent != music.parent for s in sources):
        sys.exit("auto edit failed: give at least one source, in the same folder as the music")
    times, bpm = beats(music)
    end = min(args.dur, duration(music))
    cuts = [0.0] + [t for t in times[::args.every] if 0.3 < t < end - 0.3] + [end]
    media = {"m": music.name, **{f"s{i}": s.name for i, s in enumerate(sources)}}
    lengths = [None if s.suffix.lower() in IMAGE_EXT else duration(s) for s in sources]
    used = [0.0] * len(sources)
    clips = []
    for n, (a, b) in enumerate(zip(cuts, cuts[1:])):
        i = n % len(sources)
        d = b - a
        if lengths[i] is None:
            clips.append({"src": f"s{i}", "dur": round(d, 3), "motion": "kenburns"})
        else:
            if used[i] + d > lengths[i]:
                used[i] = 0.0
            clips.append({"src": f"s{i}", "in": round(used[i], 3), "out": round(min(used[i] + d, lengths[i]), 3), "mute": True})
            used[i] += d
    w, h = (int(x) for x in args.size.split("x"))
    plan = {"v": 1, "size": [w, h], "media": media, "clips": clips, "music": {"src": "m", "vol": 1.0}}
    render(plan, music.parent, Path(args.out).resolve(), args.preview, tmp)
    print(f"mapped {len(clips)} cuts at {bpm:.0f} BPM: " + " ".join(f"{c:.2f}" for c in cuts[1:-1][:20]))


def rmbg(args, tmp):
    from PIL import Image
    from rembg import new_session, remove
    src = Path(args.video).resolve()
    total = duration(src)
    if total > args.max + 0.05:
        sys.exit(f"auto edit failed: rmbg takes clips up to {args.max}s (this one is {total:.1f}s); cut it first")
    fps = 15
    run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vf", f"fps={fps},scale='min(720,iw)':-2", f"{tmp}/f%05d.png"])
    session = new_session("isnet-general-use")
    frames = sorted(Path(tmp).glob("f*.png"))
    for f in frames:
        remove(Image.open(f).convert("RGB"), session=session).save(f)
    run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", f"{tmp}/f%05d.png", "-i", src, "-map", "0:v", "-map", "1:a?",
         "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "30", "-row-mt", "1", "-c:a", "libopus", "-shortest", Path(args.out).resolve()])
    print(f"wrote {args.out}: {len(frames)} frames cut out")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("autocut")
    a.add_argument("video")
    a.add_argument("out")
    a.add_argument("--db", type=float, default=-35)
    a.add_argument("--min", type=float, default=0.5)
    b = sub.add_parser("beatsync")
    b.add_argument("music")
    b.add_argument("out")
    b.add_argument("sources", nargs="+")
    b.add_argument("--every", type=int, default=2)
    b.add_argument("--dur", type=float, default=30)
    for p in (a, b):
        p.add_argument("--size", default="1080x1920")
        p.add_argument("--preview", action="store_true")
    r = sub.add_parser("rmbg")
    r.add_argument("video")
    r.add_argument("out")
    r.add_argument("--max", type=float, default=10)
    args = ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        {"autocut": autocut, "beatsync": beatsync, "rmbg": rmbg}[args.cmd](args, tmp)


if __name__ == "__main__":
    main()
