"""Ear check (engine-sounds task 4): when is each sound effect heard, compared with its cue time?

CLI:  python3 scripts/ear_onsets.py                      table: attack and peak delay of every built-in effect
      python3 scripts/ear_onsets.py STEM cues.json       onset near each cue in an effects-only file (out/sfx.wav)
On a full mix, voice and music can mask an effect: use the effects stem. numpy only.
onset = first 5 ms frame within 20 dB of the effect's peak; peak = loudest frame. Music timing is not checked.
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import ear_levels as ear  # noqa: E402

STEP = 0.005
BELOW_PEAK = 20.0
BUILT_IN = ["whoosh", "swish", "pop", "click", "tick", "ding", "correct", "wrong", "riser", "slide", "strike",
            "highlight", "reveal"]


def envelope(x, rate):
    size = int(STEP * rate)
    x = np.asarray(x, dtype=np.float64)[: len(x) // size * size]
    return 20 * np.log10(np.maximum(np.sqrt((x.reshape(-1, size) ** 2).mean(axis=1)), 1e-6))


def shape(x, rate):
    """(onset seconds, peak seconds) from the start of x, or None if x is silent."""
    db = envelope(x, rate)
    if db.size == 0 or db.max() <= -100:
        return None
    return (round(float(np.argmax(db >= db.max() - BELOW_PEAK)) * STEP, 3), round(float(np.argmax(db)) * STEP, 3))


def at_cues(x, rate, cues, before=0.2, after=0.8):
    rows = []
    for cue in cues:
        start = max(0.0, cue["at"] - before)
        found = shape(x[int(start * rate): int((cue["at"] + after) * rate)], rate)
        row = {"name": cue.get("name"), "at": cue["at"], "onset_delay": None, "peak_delay": None}
        if found:
            row["onset_delay"] = round(start + found[0] - cue["at"], 3)
            row["peak_delay"] = round(start + found[1] - cue["at"], 3)
        rows.append(row)
    return rows


def table():
    import render_html as rh
    rows = []
    for name in BUILT_IN:
        onset, peak = shape(rh.effect(name), rh.SR)
        rows.append({"name": name, "onset": onset, "peak": peak})
    return rows


if __name__ == "__main__":
    if len(sys.argv) == 1:
        for r in table():
            print(f"{r['name']:10} onset {r['onset']:.3f}  peak {r['peak']:.3f}")
    else:
        cues = json.loads(pathlib.Path(sys.argv[2]).read_text())
        print(json.dumps(at_cues(ear.decode(sys.argv[1]), ear.vm.SR, cues), indent=1))
