#!/usr/bin/env python3
"""Storyboard validator (planning/QC only, NOT a render builder).

Usage: python scripts/storyboard_validate.py storyboard.json
Exit 0 = no errors (warnings may exist), exit 1 = errors.

Format (JSON):
{"duration": 30.0,
 "scenes": [{"id": 1, "start": 0, "end": 5, "mood": "sad", "voice": "line text",
             "assets": ["FX.world room"], "music": "sad", "sfx": ["sigh"],
             "transition": "fade", "peak": false}]}
Only id, start, end, mood and (voice or text) are required.
"""
import json
import math
import sys

MOODS = {
    "happy", "excited", "sad", "tender", "angry", "scared", "whisper", "serious", "funny", "tired",
    "hook", "teach", "example", "calm", "cta", "tense", "epic", "romantic", "suspense", "love",
}
MUSIC = {"happy", "sad", "tense", "epic", "calm", "funny", "romantic", "none"}
GAP_WARN = 1.0      # seconds of nothing between two scenes
TAIL_WARN = 3.0     # seconds of nothing at the end
SCENE_MIN, SCENE_MAX = 1.0, 12.0
PEAK_WINDOW = 10.0  # at most one peak per this many seconds


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def validate(data):
    errors, warnings = [], []
    if not isinstance(data, dict):
        return ["top level must be an object with duration and scenes"], warnings
    dur = data.get("duration")
    if not _num(dur) or dur <= 0:
        errors.append("duration must be a number above 0")
        dur = None
    scenes = data.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        errors.append("scenes must be a non-empty list")
        return errors, warnings

    seen_ids = set()
    good = []
    for i, s in enumerate(scenes):
        tag = f"scene #{i + 1}"
        if not isinstance(s, dict):
            errors.append(f"{tag}: must be an object")
            continue
        sid = s.get("id")
        if sid is None:
            errors.append(f"{tag}: id missing")
        elif not isinstance(sid, (int, str)) or isinstance(sid, bool):
            errors.append(f"{tag}: id must be a number or text")
            sid = None
        elif sid in seen_ids:
            errors.append(f"{tag}: duplicate id {sid}")
        else:
            seen_ids.add(sid)
        if sid is not None:
            tag = f"scene {sid}"
        a, b = s.get("start"), s.get("end")
        if not _num(a) or not _num(b):
            errors.append(f"{tag}: start and end must be numbers")
            continue
        if a < 0 or b <= a:
            errors.append(f"{tag}: need 0 <= start < end (got {a}, {b})")
            continue
        mood = s.get("mood")
        if not mood:
            errors.append(f"{tag}: mood missing")
        elif not isinstance(mood, str) or mood not in MOODS:
            errors.append(f"{tag}: unknown mood '{mood}'")
        if not (s.get("voice") or s.get("text")):
            errors.append(f"{tag}: voice or text missing (every scene needs something said or shown)")
        mus = s.get("music")
        if mus is not None and (not isinstance(mus, str) or mus not in MUSIC):
            errors.append(f"{tag}: unknown music '{mus}'")
        for key in ("assets", "sfx"):
            v = s.get(key)
            if v is not None and not (isinstance(v, list) and all(isinstance(x, str) for x in v)):
                errors.append(f"{tag}: {key} must be a list of strings")
        length = b - a
        if length < SCENE_MIN:
            warnings.append(f"{tag}: only {length:.1f} s long")
        elif length > SCENE_MAX:
            warnings.append(f"{tag}: {length:.1f} s long, consider splitting")
        good.append((a, b, s, tag))

    good.sort(key=lambda g: g[0])
    for prev, cur in zip(good, good[1:]):
        if cur[0] < prev[1] - 0.001:
            errors.append(f"{cur[3]} overlaps {prev[3]} ({cur[0]} < {prev[1]})")
        elif cur[0] - prev[1] > GAP_WARN:
            warnings.append(f"gap of {cur[0] - prev[1]:.1f} s between {prev[3]} and {cur[3]}")

    if good:
        if good[0][0] > GAP_WARN:
            warnings.append(f"nothing before {good[0][3]} for {good[0][0]:.1f} s")
        last = good[-1][1]
        if dur is not None:
            if last > dur + 0.01:
                errors.append(f"last scene ends at {last} after duration {dur}")
            elif dur - last > TAIL_WARN:
                warnings.append(f"{dur - last:.1f} s of nothing at the end")

    run, prev_t = 0, None
    for _, _, s, tag in good:
        t = s.get("transition")
        run = run + 1 if (t and t == prev_t) else 1
        if t and run >= 3:
            warnings.append(f"{tag}: transition '{t}' used {run} times in a row")
        prev_t = t

    peaks = [g[0] for g in good if g[2].get("peak") is True]
    for x, y in zip(peaks, peaks[1:]):
        if y - x < PEAK_WINDOW:
            warnings.append(f"two peaks {y - x:.1f} s apart (max one per {PEAK_WINDOW:.0f} s)")
    return errors, warnings


def main(argv):
    if len(argv) != 2:
        print("usage: storyboard_validate.py storyboard.json")
        return 2
    try:
        with open(argv[1], encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        print(f"ERROR cannot read JSON: {e}")
        return 1
    errors, warnings = validate(data)
    for e in errors:
        print("ERROR", e)
    for w in warnings:
        print("WARN ", w)
    print(f"{len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
