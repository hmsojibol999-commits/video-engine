"""Test for the 6 comedy/city sounds (task 36). Run: python scripts/test_sfx_comedy.py (numpy only).
Checks sound properties (finite, peak, not silent, same input = same sound, fades, length, expected pitch area).
It does NOT judge how it sounds by ear."""
import sys
import os

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sfx_library as L

NAMES = {  # name: (min s, max s, expected centroid range Hz)
    "slide_whistle": (0.6, 0.8, (500, 3000)),
    "sad_trombone": (2.8, 3.3, (150, 1200)),
    "bonk": (0.2, 0.35, (100, 1500)),
    "slap": (0.15, 0.3, (800, 8000)),
    "birds": (2.5, 3.6, (2500, 6000)),
    "traffic": (3.0, 3.4, (60, 1500)),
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
    check(rms > 0.003, f"{name}: not silent in the middle rms {rms:.3f}")
    check(abs(float(x[0])) < 0.05 and abs(float(x[-1])) < 0.05, f"{name}: starts and ends near zero")
    spec = np.abs(np.fft.rfft(x))
    f = np.fft.rfftfreq(len(x), 1 / L.SR)
    c = float((spec * f).sum() / max(spec.sum(), 1e-9))
    cent[name] = c
    check(flo <= c <= fhi, f"{name}: centroid {c:.0f} Hz in {flo}-{fhi}")
# the whistle must rise: second half brighter than the first
w = L.make("slide_whistle")


def _cent(y):
    s = np.abs(np.fft.rfft(y))
    return float((s * np.fft.rfftfreq(len(y), 1 / L.SR)).sum() / max(s.sum(), 1e-9))


check(_cent(w[len(w) // 2:]) > _cent(w[: len(w) // 2]), "slide_whistle rises")
check(cent.get("birds", 0) > cent.get("traffic", 1e9), "birds brighter than traffic")
names_ts = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cloudflare", "htmlspec.ts"), encoding="utf-8").read()
doc_ts = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cloudflare", "toolbox-doc.ts"), encoding="utf-8").read()
for name in NAMES:
    check(f'"{name}"' in names_ts, f"{name}: in SFX_NAMES")
    check(name in doc_ts, f"{name}: in toolbox doc")
print("FAILED: " + str(fails) if fails else "ALL PASS")
sys.exit(1 if fails else 0)
