"""Tests for ear_onsets on bursts placed at known times."""
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import ear_onsets as eo  # noqa: E402

RATE = 16000
x = np.zeros(RATE * 4)
burst = 0.3 * np.sin(2 * np.pi * 500 * np.arange(1600) / RATE)
for at in (1.0, 2.6):
    x[int(at * RATE): int(at * RATE) + 1600] = burst
rows = eo.at_cues(x, RATE, [{"at": 1.0}, {"at": 2.5}], after=0.6)
assert abs(rows[0]["onset_delay"]) <= 0.01, rows
assert abs(rows[1]["onset_delay"] - 0.1) <= 0.01, rows
assert eo.shape(np.zeros(RATE), RATE) is None
print("ear_onsets ok")
