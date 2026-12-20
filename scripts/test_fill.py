#!/usr/bin/env python3
"""Test of photo_parallax.fill_hole (task 23): a red square on a gradient must disappear from the background plate.
Runs in the render image: python3 scripts/test_fill.py"""
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from photo_parallax import fill_hole

y, x = np.mgrid[0:600, 0:400]
bg = np.stack([x * 255 / 400, y * 255 / 600, np.full(x.shape, 128.0)], -1).astype(np.uint8)
img = bg.copy()
img[200:400, 120:280] = (255, 0, 0)
alpha = np.zeros(x.shape, np.uint8)
alpha[200:400, 120:280] = 255
cut = Image.fromarray(np.dstack([img, alpha]))
out = np.asarray(fill_hole(Image.fromarray(img), cut), np.float32)
err = np.abs(out - bg.astype(np.float32))[200:400, 120:280]
before = np.abs(img.astype(np.float32) - bg.astype(np.float32))[200:400, 120:280]
far = np.abs(out - img.astype(np.float32))[:150].max()
print(f"hole error before {before.mean():.1f}, after {err.mean():.1f} (max {err.max():.0f}); change far from hole {far:.0f}")
full = fill_hole(Image.fromarray(img), Image.new("RGBA", (400, 600), (0, 0, 0, 255)))
print("full cover keeps photo:", np.array_equal(np.asarray(full), img))
t = time.time()
big = Image.new("RGB", (3000, 4000), (10, 20, 30))
fill_hole(big, Image.new("RGBA", (3000, 4000), (0, 0, 0, 0)))
print(f"12 MP fill: {time.time() - t:.1f} s")
assert err.mean() < 25 and far <= 1
print("PASS")
