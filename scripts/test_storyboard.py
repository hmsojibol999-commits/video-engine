#!/usr/bin/env python3
"""Unit test for scripts/storyboard_validate.py. Run: python scripts/test_storyboard.py (python only, no packages)."""
import copy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from storyboard_validate import validate  # noqa: E402

GOOD = {
    "duration": 20,
    "scenes": [
        {"id": 1, "start": 0, "end": 6, "mood": "hook", "voice": "Why?", "music": "calm", "transition": "fade"},
        {"id": 2, "start": 6, "end": 13, "mood": "sad", "voice": "He lost it.", "music": "sad", "sfx": ["sigh"], "peak": True},
        {"id": 3, "start": 13, "end": 19, "mood": "cta", "text": "Follow", "music": "happy"},
    ],
}

fails = []


def case(name, mutate, want_err=None, want_warn=None):
    d = copy.deepcopy(GOOD)
    mutate(d)
    errs, warns = validate(d)
    ok = True
    if want_err is None and errs:
        ok = False
    if want_err is not None and not any(want_err in e for e in errs):
        ok = False
    if want_warn is not None and not any(want_warn in w for w in warns):
        ok = False
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  errs={errs} warns={warns}"))
    if not ok:
        fails.append(name)


def set_scene(i, **kw):
    def f(d):
        d["scenes"][i].update(kw)
    return f


case("good storyboard has no errors and no warnings", lambda d: None)
errs, warns = validate(copy.deepcopy(GOOD))
if warns:
    print("FAIL good storyboard has warnings:", warns)
    fails.append("good warnings")
case("empty object", lambda d: d.clear(), "duration must be")
print("PASS" if validate([])[0] else "FAIL", "list at top level is an error")
case("scenes missing", lambda d: d.pop("scenes"), "scenes must be")
case("duration missing", lambda d: d.pop("duration"), "duration must be")
case("duplicate id", set_scene(1, id=1), "duplicate id")
case("id missing", lambda d: d["scenes"][0].pop("id"), "id missing")
case("end before start", set_scene(0, start=5, end=2), "need 0 <= start < end")
case("start not a number", set_scene(0, start="a"), "must be numbers")
case("unknown mood", set_scene(0, mood="grumpy"), "unknown mood")
case("mood missing", lambda d: d["scenes"][0].pop("mood"), "mood missing")
case("no voice and no text", lambda d: d["scenes"][2].pop("text"), "voice or text missing")
case("unknown music", set_scene(0, music="jazz"), "unknown music")
case("sfx not a list of strings", set_scene(1, sfx=[1]), "sfx must be a list")
case("overlap", set_scene(1, start=5), "overlaps")
case("gap warns", set_scene(2, start=15, end=19), None, "gap of")
case("ends after duration", set_scene(2, end=21), "after duration")
case("dead tail warns", lambda d: d.update(duration=30), None, "nothing at the end")
case("too long scene warns", lambda d: (d.update(duration=30), d["scenes"][2].update(start=13, end=29)), None, "consider splitting")
case("three same transitions warn", lambda d: [s.update(transition="fade") for s in d["scenes"]], None, "in a row")
case("two peaks too close warn", set_scene(0, peak=True), None, "two peaks")
case("order does not matter (sorted)", lambda d: d["scenes"].reverse())
case("NaN start refused", set_scene(0, start=float("nan")), "must be numbers")
case("NaN end refused", set_scene(0, end=float("nan")), "must be numbers")
case("NaN duration refused", lambda d: d.update(duration=float("nan")), "duration must be")
case("infinite duration refused", lambda d: d.update(duration=float("inf")), "duration must be")
case("infinite end refused", set_scene(2, end=float("inf")), "must be numbers")
case("id is a list: error, no crash", set_scene(0, id=[1]), "id must be")
case("mood is a list: error, no crash", set_scene(0, mood=["sad"]), "unknown mood")
case("music is a list: error, no crash", set_scene(0, music=["sad"]), "unknown music")

if fails:
    print(f"{len(fails)} FAILED: {fails}")
    sys.exit(1)
print("ALL PASS")
