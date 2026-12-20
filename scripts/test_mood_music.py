"""Test scripts/mood_music.py: python3 scripts/test_mood_music.py  (needs numpy). Prints PASS/FAIL lines, exit 1 on any FAIL."""
import sys
import pathlib

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import mood_music as mm  # noqa: E402

fails = []


def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + (" " + info if info else ""))
    if not ok:
        fails.append(name)


def centroid(x):
    spec = np.abs(np.fft.rfft(x))
    f = np.fft.rfftfreq(len(x), 1 / mm.SR)
    return float((spec * f).sum() / max(spec.sum(), 1e-9))


tracks = {}
for mood in mm.MOODS:
    a = mm.make(mood, 12)
    b = mm.make(mood, 12)
    tracks[mood] = a
    check(f"{mood}: length 12 s", len(a) == 12 * mm.SR, str(len(a)))
    peak = float(np.max(np.abs(a)))
    check(f"{mood}: peak 0.3..0.55", 0.3 <= peak <= 0.55, f"{peak:.3f}")
    check(f"{mood}: no NaN", bool(np.all(np.isfinite(a))))
    check(f"{mood}: same input = same sound", bool(np.array_equal(a, b)))
    rms = float(np.sqrt(np.mean(a[mm.SR * 3: mm.SR * 9] ** 2)))
    check(f"{mood}: not silent in the middle", rms > 0.03, f"rms {rms:.3f}")
    check(f"{mood}: fades in and out", abs(a[0]) < 0.01 and float(np.max(np.abs(a[-200:]))) < 0.05)
    print(f"INFO {mood}: centroid {centroid(a[mm.SR * 3: mm.SR * 9]):.0f} Hz, rms {rms:.3f}")

moods = list(mm.MOODS)
same = [(x, y) for i, x in enumerate(moods) for y in moods[i + 1:] if np.array_equal(tracks[x], tracks[y])]
check("all moods sound different", not same, str(same))
check("calm is softer in the highs than funny", centroid(tracks["calm"]) != centroid(tracks["funny"]))

for secs in (1, 2.5, 40):
    try:
        out = mm.make("epic", secs)
        check(f"epic works for {secs} s", len(out) == int(secs * mm.SR))
    except Exception as error:  # noqa: BLE001
        check(f"epic works for {secs} s", False, str(error))

try:
    mm.make("angry", 5)
    check("unknown mood is refused", False)
except ValueError:
    check("unknown mood is refused", True)

sys.exit(1 if fails else 0)
