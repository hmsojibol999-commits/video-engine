#!/usr/bin/env python3
"""Manifest check (task B2, project av-intelligence-engine): compare the PLAN (video_manifest.json) with the REAL render numbers.

Usage: python scripts/manifest_check.py video_manifest.json timeline.json
       python scripts/manifest_check.py video_manifest.json --lines report.txt   (voice and total only: the 'voice[i] a-b s words=n' lines of a render report)
Prints one line per difference and a list of sound cues to move. Format of the manifest: VIDEO_MANIFEST.md. timeline.json: written by render_html.
Resolved time of an anchor {voice, word} = start of that word in timeline.json (MEASURED by the voice engine's word timing).
Word timing is the voice engine's own, so a sound placed on a word is as exact as that. What is on screen at that time is NOT checked here.
"""
import argparse
import json
import re
import sys
from pathlib import Path

VOICE_TOL = 0.3     # s: planned voice start/end vs real
TOTAL_TOL = 0.5     # s: planned total vs real
ANCHOR_TOL = 0.15   # s: planned time of a motion or text vs the word it is anchored to
SFX_TOL = 0.1       # s: a sound cue further than this from where it should start is listed for moving


def resolve(anchor, timings):
    """Pure. (time, note): start of word `word` in line `voice`, or (None, why)."""
    if not isinstance(anchor, dict) or "voice" not in anchor:
        return None, "no anchor"
    v, w = anchor["voice"], anchor.get("word", 0)
    if not isinstance(v, int) or not 0 <= v < len(timings):
        return None, f"voice line {v} does not exist (render has {len(timings)})"
    words = timings[v].get("words") or []
    if not words:
        return round(float(timings[v]["start"]), 3), f"line {v} has no word times; line start used"
    if not isinstance(w, int) or not 0 <= w < len(words):
        return None, f"word {w} does not exist in line {v} (it has {len(words)})"
    return round(float(words[w]["start"]), 3), ""


def parse_report_lines(text):
    """Pure. Read 'duration=42.10s', 'voice[2] 3.10-5.40s words=7' and 'sfx pop start 0.40s' lines of a render report into a minimal timeline (no word times)."""
    timings, total, cues = {}, None, []
    for line in text.splitlines():
        m = re.search(r"duration=([\d.]+)s", line)
        if m:
            total = float(m.group(1))
        m = re.search(r"voice\[(\d+)\]\s+([\d.]+)-([\d.]+)s", line)
        if m:
            timings[int(m.group(1))] = {"start": float(m.group(2)), "end": float(m.group(3)), "words": []}
        m = re.match(r"\s*sfx\s+(\S+)\s+start\s+([\d.]+)s", line)
        if m:
            cues.append({"name": m.group(1), "at": float(m.group(2))})
    return {"timings": [timings[i] for i in sorted(timings)], "total": total, "cues": cues or None}


def check(manifest, timeline):
    """Pure. Returns {voice, total, anchored, sfx_moves, problems}; every list item is a plain string or dict."""
    timings = timeline.get("timings") or []
    res = {"voice": [], "total": None, "anchored": [], "sfx_moves": [], "problems": []}
    for v in manifest.get("voice", []):
        i = v.get("i")
        if not isinstance(i, int) or not 0 <= i < len(timings):
            res["problems"].append(f"voice line {i} is in the plan but not in the render")
            continue
        real = timings[i]
        for key in ("start", "end"):
            planned = v.get(f"expect_{key}")
            if planned is not None and abs(planned - real[key]) > VOICE_TOL:
                res["voice"].append(f"voice[{i}] {key}: planned {planned:.2f} s, real {real[key]:.2f} s ({real[key] - planned:+.2f})")
    planned_total, real_total = manifest.get("planned_total"), timeline.get("total")
    if planned_total is not None and real_total is not None and abs(planned_total - real_total) > TOTAL_TOL:
        res["total"] = f"total: planned {planned_total:.2f} s, real {real_total:.2f} s ({real_total - planned_total:+.2f})"
    cues = timeline.get("cues")
    for sc in manifest.get("scenes", []):
        sid = sc.get("id", "?")
        for kind in ("text", "motion"):
            for it in sc.get(kind, []):
                if "anchor" not in it:
                    continue
                t, note = resolve(it["anchor"], timings)
                what = it.get("text") or it.get("what") or kind
                if t is None:
                    res["problems"].append(f"{sid} {kind} '{what}': {note}")
                elif note and it["anchor"].get("word", 0) != 0:
                    res["problems"].append(f"{sid} {kind} '{what}': {note}; word time unknown, UNSURE")
                elif abs(it.get("at", t) - t) > ANCHOR_TOL:
                    res["anchored"].append(f"{sid} {kind} '{what}': planned at {it['at']:.2f} s, its word starts at {t:.2f} s ({t - it['at']:+.2f})")
        for it in sc.get("sfx", []):
            name = it.get("name")
            if "anchor" not in it:
                continue
            t, note = resolve(it["anchor"], timings)
            if t is None:
                res["problems"].append(f"{sid} sfx {name}: {note}")
                continue
            if note and it["anchor"].get("word", 0) != 0:
                res["problems"].append(f"{sid} sfx {name}: {note}; word time unknown, UNSURE")
                continue
            target = round(max(0.0, t - float(it.get("lead", 0.0))), 2)
            if cues is None:
                res["sfx_moves"].append({"name": name, "scene": sid, "should_start": target, "now": None, "note": "cues not available: set at to should_start"})
                continue
            same = [c for c in cues if c.get("name") == name]
            if not same:
                res["problems"].append(f"{sid} sfx {name}: no cue with this name in the render")
                continue
            near = min(same, key=lambda c: abs(float(c["at"]) - target))
            if abs(float(near["at"]) - target) > SFX_TOL:
                res["sfx_moves"].append({"name": name, "scene": sid, "should_start": target, "now": round(float(near["at"]), 2), "note": "move"})
    return res


def text_of(res):
    lines = []
    lines += res["voice"]
    if res["total"]:
        lines.append(res["total"])
    lines += res["anchored"]
    for m in res["sfx_moves"]:
        now = "unknown" if m["now"] is None else f"{m['now']:.2f} s"
        lines.append(f"{m['scene']} sfx {m['name']}: now {now}, should start {m['should_start']:.2f} s ({m['note']})")
    lines += [f"PROBLEM {p}" for p in res["problems"]]
    if not lines:
        return "manifest check: plan and render agree (voice, total, anchored times, sound cues)"
    return "manifest check: " + str(len(lines)) + " differences\n" + "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("manifest")
    ap.add_argument("timeline", nargs="?")
    ap.add_argument("--lines")
    args = ap.parse_args()
    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    if args.lines:
        timeline = parse_report_lines(Path(args.lines).read_text(encoding="utf-8"))
    elif args.timeline:
        timeline = json.loads(Path(args.timeline).read_text(encoding="utf-8"))
    else:
        sys.exit("give timeline.json or --lines report.txt")
    print(text_of(check(manifest, timeline)))


if __name__ == "__main__":
    main()
