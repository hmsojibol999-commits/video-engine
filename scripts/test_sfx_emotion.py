"""Test for the 7 emotion/ambience sounds (task 13). Run: python scripts/test_sfx_emotion.py (numpy only).
Checks sound properties (finite, peak, not silent, same input = same sound, fades, length, expected pitch area).
It does NOT judge how it sounds by ear."""
import sys
import os

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sfx_library as L

NAMES = {  # name: (min s, max s, expected centroid range Hz)
    "sigh": (1.2, 1.8, (200, 2500)),
    "gasp": (0.4, 0.8, (600, 4500)),
    "sad_sting": (2.5, 3.5, (150, 1500)),
    "tense_sting": (1.5, 2.2, (60, 3000)),
    "room_tone": (2.5, 3.5, (40, 700)),
    "crickets": (2.5, 3.5, (3500, 6000)),
    "crowd_murmur": (2.8, 3.6, (200, 2500)),
}
fails = []


def check(ok, msg):
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        fails.append(msg)


cent = {}
for name, (lo, hi, (flo, fhi)) in NAMES.items():
    x = L.make(name)
    check(x is not None, f"{name}: exists")
    if x is None:
        continue
    d = len(x) / L.SR
    check(lo <= d <= hi, f"{name}: length {d:.2f} s")
    check(bool(np.all(np.isfinite(x))), f"{name}: no NaN")
    peak = float(np.max(np.abs(x)))
    check(0.05 <= peak <= 0.6, f"{name}: peak {peak:.2f}")
    check(bool(np.array_equal(x, L.make(name))), f"{name}: same input = same sound")
    mid = x[len(x) // 4: 3 * len(x) // 4]
    rms = float(np.sqrt(np.mean(mid ** 2)))
    check(rms > 0.005, f"{name}: not silent in the middle rms {rms:.3f}")
    check(abs(float(x[0])) < 0.05 and abs(float(x[-1])) < 0.05, f"{name}: starts and ends near zero")
    spec = np.abs(np.fft.rfft(x))
    f = np.fft.rfftfreq(len(x), 1 / L.SR)
    c = float((spec * f).sum() / max(spec.sum(), 1e-9))
    cent[name] = c
    check(flo <= c <= fhi, f"{name}: centroid {c:.0f} Hz in {flo}-{fhi}")
check(cent.get("crickets", 0) > cent.get("room_tone", 1e9), "crickets brighter than room_tone")
check(L.make("no_such_sound") is None, "unknown name gives None")
print("FAILED: " + str(fails) if fails else "ALL PASS")
sys.exit(1 if fails else 0)
