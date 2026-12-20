"""Test for the STYLE_FX colour in voice_chatterbox (numpy only): python scripts/test_style_fx.py"""
import os
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import voice_chatterbox as cb

rate = 24000
t = np.arange(int(rate * 1.5)) / rate
buzz = sum(np.sin(2 * np.pi * 150 * k * t) / k for k in range(1, 12))
x = buzz * (0.5 + 0.5 * np.sin(2 * np.pi * 3 * t))
x = (0.2 * x / np.abs(x).max()).astype(np.float32)
x[: int(0.2 * rate)] = 0  # leading silence


def db(a, b):
    return 20 * np.log10(np.sqrt(np.mean(a * a)) / np.sqrt(np.mean(b * b)))


# flag off: every style comes back untouched (same object)
os.environ.pop("STYLE_FX", None)
assert cb.apply_style(x, rate, "whisper") is x and cb.apply_style(x, rate, "angry") is x

os.environ["STYLE_FX"] = "1"
y = cb.apply_style(x, rate, "whisper")
before, after = cb.estimate_pitch(x, rate), cb.estimate_pitch(y, rate)
print(f"whisper: pitch {before} -> {after}, level {db(y, x):+.2f} dB, len {len(x)} -> {len(y)}")
assert len(y) == len(x) and y.dtype == np.float32 and np.abs(y).max() <= 1.0
assert before is not None and abs(before - 150) < 10
assert after is None or abs(after - 150) > 20, "whisper must lose the 150 Hz pitch"
assert abs(db(y, x) + 6.0) < 1.0, db(y, x)
assert np.abs(y[: int(0.15 * rate)]).max() < 1e-3, "silence must stay silent"
assert np.array_equal(y, cb.apply_style(x, rate, "whisper")), "same input, same output"

# levels: angry louder, sad and tired quieter; intensity scales; other styles and bad input untouched
assert abs(db(cb.apply_style(x, rate, "angry"), x) - 1.0) < 0.1
assert abs(db(cb.apply_style(x, rate, "sad:1.5@boy"), x) + 2.25) < 0.1
assert db(cb.apply_style(x, rate, "tired"), x) < db(cb.apply_style(x, rate, "sad"), x) < 0
assert cb.apply_style(x, rate, "hook") is x and cb.apply_style(x, rate, "nonsense") is x
assert abs(db(cb.apply_style(x, rate, "angry:abc"), x) - 1.0) < 0.1
short = np.ones(100, dtype=np.float32) * 0.1
assert len(cb.apply_style(short, rate, "whisper")) == 100

# the cache key changes with the flag, and only with it
key_on = cb._cache_key("Hi there.", "whisper", 0)
os.environ.pop("STYLE_FX")
key_off = cb._cache_key("Hi there.", "whisper", 0)
assert key_on != key_off

# the mix keeps the style level
assert cb.style_gain_db("whisper") == -6.0 and cb.style_gain_db("sad:1.5@boy") == -2.25
assert cb.style_gain_db(None) == 0 and cb.style_gain_db("hook") == 0 and cb.style_gain_db("angry:abc") == 1.0

print("style_fx tests ok")
