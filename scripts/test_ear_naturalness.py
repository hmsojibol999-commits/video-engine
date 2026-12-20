"""Tests for ear_naturalness helpers (numpy only; the model itself needs torch and is not run here)."""
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import ear_naturalness as en  # noqa: E402

t = np.arange(16000, dtype=np.float32) / 16000
wave = (0.2 * np.sin(2 * np.pi * 200 * t)).astype(np.float32)

for kind in en.KINDS:
    out = en.damage(wave, kind)
    assert out.dtype == np.float32 and len(out) > 1000 and np.all(np.abs(out) <= 1.0), kind
    assert np.array_equal(out, en.damage(wave, kind)), f"{kind} not deterministic"
assert abs(en.damage(wave, "clip")).max() == 1.0
assert len(en.damage(wave, "pitch")) < len(wave) * 0.75
assert float(np.mean(en.damage(wave, "noise") ** 2)) > float(np.mean(wave ** 2))

assert en.pair_accuracy([3, 3, 3, 3], [2, 2, 4, 3]) == 0.5  # tie and loss count as wrong
assert en.label(0.95) == "0.95" and en.label(0.5).endswith("UNSURE")
try:
    en.pair_accuracy([1], [1, 2])
    raise SystemExit("length mismatch not rejected")
except ValueError:
    pass
print("PASS test_ear_naturalness")
