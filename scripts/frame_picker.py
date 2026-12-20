#!/usr/bin/env python3
"""Smart frame picker (task A2, project av-intelligence-engine): frames at the moments that matter, with a reason and a time.

Usage: python scripts/frame_picker.py VIDEO OUTDIR [--timeline timeline.json] [--limit 16]
Writes OUTDIR/picked.jpg (contact sheet, each frame labelled with its time and reason) and OUTDIR/picks.json.
Reasons, strongest first: line start, sfx, motion, cut, line end, even (fills the gaps). ffmpeg + numpy only, no AI.
timeline.json = the file render_html writes (timings with words, cues). Without it only cuts, motion and even frames are used.
Only measured moments are picked: a 'motion' frame is where the picture changed most, not a guess about meaning.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

PRIORITY = {"line start": 1, "sfx": 2, "motion": 3, "cut": 3, "line end": 4, "even": 5}
MIN_GAP = 0.25          # s between two picked frames
LINE_START_SHIFT = 0.08  # s after the first word starts, so the picture shows the beat, not the frame before it
SFX_SHIFT = 0.12         # s after a sound starts, so its motion is visible
LINE_END_SHIFT = -0.05


def candidates(duration, lines=None, cues=None, peaks=None, cuts=None):
    """Pure. Every moment worth a frame as (time, reason). lines = timeline timings, cues = [{at, name}], peaks = [{t}] or times, cuts = times."""
    out = []
    for line in lines or []:
        words = line.get("words") or []
        a = words[0]["start"] if words else line.get("start")
        b = words[-1]["end"] if words else line.get("end")
        if a is not None:
            out.append((float(a) + LINE_START_SHIFT, "line start"))
        if b is not None:
            out.append((float(b) + LINE_END_SHIFT, "line end"))
    for c in cues or []:
        name = re.sub(r"[^A-Za-z0-9_]", "", str(c.get("name", "")))
        out.append((float(c.get("at", 0)) + SFX_SHIFT, f"sfx {name}".strip()))
    for p in peaks or []:
        out.append((float(p["t"] if isinstance(p, dict) else p), "motion"))
    for t in cuts or []:
        out.append((float(t), "cut"))
    return [(t, why) for t, why in out if 0 <= t <= duration]


def pick(duration, cand, limit=16, min_gap=MIN_GAP):
    """Pure. Choose at most `limit` frames: strongest reason first, never closer than min_gap, then fill the empty stretches evenly.
    Returns [{t, why}] sorted by time."""
    if duration <= 0 or limit <= 0:
        return []
    chosen = []
    for t, why in sorted(cand, key=lambda c: (PRIORITY.get(c[1].split()[0] if c[1].startswith("sfx") else c[1], 3), c[0])):
        if len(chosen) >= limit:
            break
        if all(abs(t - c["t"]) >= min_gap for c in chosen):
            chosen.append({"t": round(t, 2), "why": why})
    # fill: while there is room, put a frame in the middle of the widest gap that is at least 2 * min_gap wide
    while len(chosen) < limit:
        marks = sorted([0.0] + [c["t"] for c in chosen] + [duration])
        gap, a = max(((b - a_, a_) for a_, b in zip(marks, marks[1:])), key=lambda g: g[0]) if len(marks) > 1 else (0, 0)
        if gap < 2 * min_gap:
            break
        chosen.append({"t": round(a + gap / 2, 2), "why": "even"})
    return sorted(chosen, key=lambda c: c["t"])


def label_of(p):
    return re.sub(r"[^A-Za-z0-9. ]", " ", f"{p['t']:.2f} s {p['why']}")


def sheet(video, outdir, picks, cols=4):
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    shots = []
    for i, p in enumerate(picks):
        shot = outdir / f"k_{i:02d}.jpg"
        label = f",drawtext=text='{label_of(p)}':x=6:y=6:fontsize=20:fontcolor=white:box=1:boxcolor=black@0.6"
        for extra in (label, ""):
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{p['t']:.2f}", "-i", str(video), "-frames:v", "1", "-vf", f"scale=320:-2{extra}", str(shot)])
            if shot.exists():
                shots.append(shot)
                break
    if not shots:
        return None
    out = outdir / "picked.jpg"
    rows = (len(shots) + cols - 1) // cols
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(outdir / "k_%02d.jpg"), "-vf", f"tile={cols}x{rows}:padding=4:color=white", "-frames:v", "1", "-q:v", "4", str(out)])
    for s in shots:
        s.unlink()
    return out.name if out.exists() else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("outdir")
    ap.add_argument("--timeline")
    ap.add_argument("--limit", type=int, default=16)
    args = ap.parse_args()
    import analyze_media as A   # late: it needs numpy and ffmpeg, the pure functions above do not
    info = A.ffprobe(args.video)
    if not info["video"]:
        sys.exit("no picture in this file")
    duration, fps = info["duration"], info["video"]["fps"]
    lines = cues = None
    if args.timeline:
        tl = json.loads(Path(args.timeline).read_text(encoding="utf-8"))
        lines, cues = tl.get("timings"), tl.get("cues")
    peaks = A.transition_peaks(A.frame_diffs(args.video), fps, count=6)
    cuts = A.scene_changes(args.video)
    picks = pick(duration, candidates(duration, lines, cues, peaks, cuts), args.limit)
    made = sheet(args.video, args.outdir, picks)
    Path(args.outdir, "picks.json").write_text(json.dumps({"duration": duration, "picks": picks, "sheet": made}, indent=1), encoding="utf-8")
    print(f"{len(picks)} frames -> {made}")
    for p in picks:
        print(f"  {p['t']:7.2f} s  {p['why']}")


if __name__ == "__main__":
    main()
