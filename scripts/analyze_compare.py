"""Compare mode (task 15): the same measurements on two files (before / after), then the differences.

Words come from faster-whisper small.en on both files; pictures are compared once per second at 64x36 gray.
A word difference that may be a mishearing is marked UNSURE.
"""
import difflib
import json
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np

PICTURE_CHANGED = 6.0   # mean gray difference (0-255); smaller is treated as encoding noise
LOW_PROB = 0.6
MAX_MINUTES = 8          # two files and two transcripts must fit in the job's time limit


def norm(word):
    return re.sub(r"[^a-z0-9']", "", word.lower())


def word_diff(before, after):
    a = [w for w in before if norm(w["text"])]
    b = [w for w in after if norm(w["text"])]
    matcher = difflib.SequenceMatcher(None, [norm(w["text"]) for w in a], [norm(w["text"]) for w in b], autojunk=False)
    out = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        old, new = a[i1:i2], b[j1:j2]
        out.append({"before": " ".join(w["text"] for w in old), "after": " ".join(w["text"] for w in new),
                    "before_at": old[0]["start"] if old else None, "after_at": new[0]["start"] if new else None,
                    "unsure": any(w.get("prob", 1) < LOW_PROB for w in old + new)})
    return out


def thumbs(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-an", "-vf", "fps=1,scale=64:36,format=gray", "-f", "rawvideo", "-"],
                         check=True, capture_output=True).stdout
    count = len(raw) // (64 * 36)
    return np.frombuffer(raw[:count * 64 * 36], np.uint8).reshape(count, 36, 64).astype(np.int16)


def picture_diff(before, after):
    """Spans of seconds (same time in both files) where the picture differs."""
    spans = []
    for sec in range(min(len(before), len(after))):
        if float(np.abs(before[sec] - after[sec]).mean()) <= PICTURE_CHANGED:
            continue
        if spans and spans[-1][1] == sec:
            spans[-1][1] = sec + 1
        else:
            spans.append([sec, sec + 1])
    return spans


def compare(before, after, outdir):
    import analyze_media
    import transcribe_fallback
    outdir.mkdir(parents=True, exist_ok=True)
    for name, path in (("before", before), ("after", after)):
        length = analyze_media.ffprobe(path)["duration"]
        if length > MAX_MINUTES * 60:
            raise ValueError(f"compare: the {name} file is {length / 60:.1f} min; limit is {MAX_MINUTES} min each")
    reports, words = [], []
    for name, path in (("before", before), ("after", after)):
        work = Path("/tmp/compare") / name
        report, _ = analyze_media.analyze(path, work)
        reports.append(report)
        words.append(transcribe_fallback.transcribe(path)["words"] if report["probe"]["audio"] else [])
        if (work / "frames.jpg").exists():
            shutil.copy(work / "frames.jpg", outdir / f"{name}_frames.jpg")
    a, b = reports
    lines = ["COMPARE before -> after (words: faster-whisper small.en)"]
    da, db = a["probe"]["duration"], b["probe"]["duration"]
    lines.append(f"length: {da:.2f} s -> {db:.2f} s ({db - da:+.2f})")
    la, lb = a["loudness"], b["loudness"]
    if la and lb:
        lines.append(f"loudness: {la['lufs']} -> {lb['lufs']} LUFS ({lb['lufs'] - la['lufs']:+.1f}), true peak {la['true_peak_dbtp']} -> {lb['true_peak_dbtp']} dBTP")
    else:
        lines.append(f"sound: before {'yes' if a['probe']['audio'] else 'no'}, after {'yes' if b['probe']['audio'] else 'no'}")
    diffs = word_diff(*words)
    lines.append(f"words: {len(words[0])} -> {len(words[1])}, {len(diffs)} difference(s)")
    for d in diffs[:40]:
        at = f"before {d['before_at']}" if d["after_at"] is None else f"after {d['after_at']}"
        lines.append(f"- {at} s: '{d['before']}' -> '{d['after']}'" + (" UNSURE" if d["unsure"] else ""))
    spans = None
    if a["probe"]["video"] and b["probe"]["video"]:
        spans = picture_diff(thumbs(before), thumbs(after))
        lines.append("picture differs (1 s steps, same time in both): " + (", ".join(f"{s}-{e} s" for s, e in spans[:30]) or "none seen"))
    else:
        lines.append("picture: not compared (a file has no video)")
    for name, report in (("before", a), ("after", b)):
        lines.append(f"{name} findings: " + ("; ".join(f["text"] for f in report["findings"][:10]) or "none"))
    text = "\n".join(lines)
    (outdir / "report.txt").write_text(text)
    (outdir / "compare.json").write_text(json.dumps({"words": diffs, "picture": spans}))
    return text
