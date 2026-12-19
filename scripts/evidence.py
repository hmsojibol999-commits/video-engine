#!/usr/bin/env python3
"""Evidence fusion (task A4, project av-intelligence-engine): one time-sorted list from every measurement we have.

Usage: python scripts/evidence.py DIR [--report report.json] [--picks picks.json] [--sensors sensors.json] [--timeline timeline.json]
Default: each file is looked up inside DIR; a missing file is just skipped. Writes DIR/evidence.json and DIR/evidence.txt.
Every item: {t, end, source, kind, text, status}. status is 'measured' (a program saw it) or 'unsure' (the program said UNSURE, or its score is weak).
Nothing here is guessed and nothing says what a picture MEANS: look at the picked frames for that. Unmeasured stays out.
Sources: analyze_media (findings, cuts, transitions), yamnet (sound tags), render_html (voice lines and sfx cues from timeline.json),
tesseract / numpy (sensors.py), frame_picker (frames to look at). It reads their files only; it never changes them.
"""
import argparse
import json
from pathlib import Path

NEAR = 0.3        # s: an item this close to a picked frame points to it
MAX_LINES = 120   # the text report stays short


def _item(t, end, source, kind, text, unsure=False):
    return {"t": round(float(t), 2), "end": round(float(end if end is not None else t), 2), "source": source, "kind": kind,
            "text": text, "status": "unsure" if unsure else "measured"}


def fuse(report=None, picks=None, sensors=None, timeline=None):
    """Pure. Inputs are the parsed JSON dicts (any may be None). Returns the items sorted by time."""
    items = []
    for f in (report or {}).get("findings", []):
        items.append(_item(f["start"], f.get("end"), "analyze_media", f["kind"], f["text"], "UNSURE" in f["text"]))
    for t in (report or {}).get("scenes", []):
        items.append(_item(t, t, "analyze_media", "cut", "hard cut"))
    for tr in (report or {}).get("transitions", []):
        items.append(_item(tr["t"], tr["t"], "analyze_media", "transition", f"big picture change (score {tr.get('score')})"))
    for e in (report or {}).get("sounds", []) or []:
        items.append(_item(e["start"], e["end"], "yamnet", "sound", f"{e['tag']} (score {e['score']})", bool(e.get("unsure"))))
    for i, line in enumerate((timeline or {}).get("timings", [])):
        items.append(_item(line["start"], line["end"], "render_html", "voice", f"line {i}: {line['text'][:80]}"))
    for c in (timeline or {}).get("cues", []):
        items.append(_item(c.get("at", 0), c.get("at", 0), "render_html", "sfx", f"sound {c.get('name')} starts"))
    for r in (sensors or {}).get("results", []):
        if "error" in r:
            continue
        t = r["t"]
        cols = ", ".join(f"{c['hex']} {c['share']:.0%}" for c in r.get("palette", {}).get("colours", [])[:3])
        if cols:
            items.append(_item(t, t, "numpy", "colours", cols))
        lum = r.get("luma", {})
        if lum and lum.get("note") != "normal":
            items.append(_item(t, t, "numpy", "brightness", f"{lum['note']} (mean {lum['mean']})"))
        mo = r.get("motion")
        if mo and "no whole-picture shift" not in mo["note"]:
            items.append(_item(t, t + 0.2, "numpy", "motion", mo["note"], "UNSURE" in mo["note"]))
        for line in (r.get("text", {}).get("lines") or []):
            items.append(_item(t, t, "tesseract", "on_screen_text", f"\"{line['text']}\" (conf {line['conf']})", bool(line.get("unsure"))))
    frames = [p["t"] for p in (picks or {}).get("picks", [])]
    for it in items:
        near = [f for f in frames if abs(f - it["t"]) <= NEAR]
        if near:
            it["frame"] = min(near, key=lambda f: abs(f - it["t"]))
    for p in (picks or {}).get("picks", []):
        items.append(_item(p["t"], p["t"], "frame_picker", "frame", f"frame to look at: {p['why']}"))
    return sorted(items, key=lambda x: (x["t"], x["source"], x["kind"]))


def text_of(items):
    """Pure. Short text report: counts first, then one line per item."""
    if not items:
        return "evidence: nothing measured"
    n_unsure = sum(1 for i in items if i["status"] == "unsure")
    sources = sorted({i["source"] for i in items})
    out = [f"EVIDENCE {len(items)} items ({len(items) - n_unsure} measured, {n_unsure} unsure) from: {', '.join(sources)}",
           "Meaning (what a picture shows) is NOT here: look at the 'frame' items."]
    for it in items[:MAX_LINES]:
        span = f"{it['t']:.2f}" if it["end"] <= it["t"] else f"{it['t']:.2f}-{it['end']:.2f}"
        ref = f" [frame {it['frame']:.2f}]" if "frame" in it else ""
        out.append(f"{span} s [{it['status']}] {it['source']}/{it['kind']}: {it['text']}{ref}")
    if len(items) > MAX_LINES:
        out.append(f"... {len(items) - MAX_LINES} more in evidence.json")
    return "\n".join(out)


def _load(path):
    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    for name in ("report", "picks", "sensors", "timeline"):
        ap.add_argument(f"--{name}")
    args = ap.parse_args()
    d = Path(args.dir)
    data = {n: _load(getattr(args, n) or d / f"{n}.json") for n in ("report", "picks", "sensors", "timeline")}
    items = fuse(**data)
    (d / "evidence.json").write_text(json.dumps({"items": items}, indent=1, ensure_ascii=False), encoding="utf-8")
    text = text_of(items)
    (d / "evidence.txt").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
