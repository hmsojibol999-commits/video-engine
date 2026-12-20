"""Unit test for scripts/sound_presets.py (numpy only)."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sound_presets as sp

SR = sp.SR


def click(at, length=0.05, total=2.0):
    x = np.zeros(int(total * SR))
    i = int(at * SR)
    t = np.arange(int(length * SR)) / SR
    x[i:i + len(t)] = np.sin(2 * np.pi * 1000 * t) * np.exp(-60 * t)
    return x


def test_presets():
    assert sp.preset("nope") == sp.preset("clean")
    assert sp.preset() == sp.preset(sp.DEFAULT)
    for name, p in sp.PRESETS.items():
        assert 0 < p["music_volume"] <= 0.5, name
        assert 0 <= p["duck"] <= 1 and 0 <= p["reverb_mix"] <= 0.5, name
    p = sp.preset("punchy")
    p["music_volume"] = 9
    assert sp.PRESETS["punchy"]["music_volume"] != 9  # copy, not a view


def test_reverb():
    x = click(0.1)
    y = sp.reverb(x, mix=0.3, decay=0.6)
    assert len(y) == len(x) + int(0.6 * SR)
    assert np.all(np.isfinite(y))
    tail = y[int(0.2 * SR):int(0.5 * SR)]  # dry click ended at 0.15 s: anything here is reverb
    assert float(np.max(np.abs(tail))) > 1e-3  # a real tail exists
    assert np.allclose(sp.reverb(x, mix=0.0), x)  # mix 0 leaves it alone
    assert np.array_equal(sp.reverb(x, 0.3, 0.6), y)  # seeded: same every run
    o = sp.onsets(y)
    assert o and abs(o[0] - 0.1) < 0.03, o  # dry onset not moved by the reverb


def test_layer():
    a, b = click(0.0, total=1.0), click(0.0, total=1.0)
    out = sp.layer([(0.0, a, 1.0), (0.5, b, 1.0), (0.5, b, 3.0)])
    assert float(np.max(np.abs(out))) <= 0.98 + 1e-9
    assert len(out) == int(0.5 * SR) + len(b)
    quiet = sp.layer([(0.0, a * 0.1, 1.0)])
    assert np.allclose(quiet, a * 0.1)  # no scaling when under the limit


def test_onsets():
    x = click(0.30) + click(1.20)
    o = sp.onsets(x)
    assert len(o) == 2, o
    assert abs(o[0] - 0.30) < 0.03 and abs(o[1] - 1.20) < 0.03, o
    assert sp.onsets(np.zeros(SR)) == []
    assert sp.onsets(np.zeros(10)) == []


if __name__ == "__main__":
    for fn in (test_presets, test_reverb, test_layer, test_onsets):
        fn()
        print("ok", fn.__name__)
