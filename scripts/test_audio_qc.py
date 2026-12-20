#!/usr/bin/env python3
"""Unit test for the audio QC additions in scripts/analyze_media.py (task 37). Run: python scripts/test_audio_qc.py (numpy only)."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze_media as A  # noqa: E402

SR = A.SR
fails = []


def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  {info}"))
    if not ok:
        fails.append(name)


def tone(seconds, amp, freq=220):
    t = np.arange(int(seconds * SR)) / SR
    return (amp * 32767 * np.sin(2 * np.pi * freq * t)).astype(np.int16)


def cat(*xs):
    return np.concatenate(xs)


steady = tone(4, 0.1)
check("steady tone: no jump", A.volume_jumps(steady) == [])

j = A.volume_jumps(cat(tone(3, 0.02), tone(2, 0.7)))
check("quiet to loud: one jump near 3 s", len(j) == 1 and abs(j[0]["start"] - 2.75) < 0.01 and j[0]["change_db"] > 20, j)

j = A.volume_jumps(cat(tone(3, 0.7), tone(2, 0.02)))
check("loud to quiet: one negative jump", len(j) == 1 and j[0]["change_db"] < -20, j)

check("sound to silence is not a jump", A.volume_jumps(cat(tone(3, 0.5), np.zeros(2 * SR, np.int16))) == [])
check("silence to sound is not a jump", A.volume_jumps(cat(np.zeros(2 * SR, np.int16), tone(3, 0.5))) == [])

fade = cat(*[tone(0.5, a) for a in np.linspace(0.02, 0.7, 12)])
check("slow fade up (2-3 dB steps) is not a jump", A.volume_jumps(fade) == [], A.volume_jumps(fade))

check("under 1 s of audio: no jump, no crash", A.volume_jumps(tone(0.6, 0.5)) == [])
check("empty: no jump", A.volume_jumps(np.array([], np.int16)) == [])

# findings_of carries the jump through with a time
report = {"probe": {"duration": 5.0, "audio": {"duration": 5.0}, "video": None}, "loudness": None, "silence": [],
          "clipping": {"spans": []}, "black": [], "frozen": [], "blurry": [], "offset": 0.0,
          "jumps": [{"start": 2.75, "end": 3.25, "change_db": 24.1}]}
f = A.findings_of(report)
check("findings_of lists volume_jump with times", len(f) == 1 and f[0]["kind"] == "volume_jump" and f[0]["start"] == 2.75 and "+24.1 dB" in f[0]["text"], f)
report.pop("jumps")
check("old report without jumps still works", A.findings_of(report) == [])

print("FAILED: " + str(fails) if fails else "ALL PASS")
sys.exit(1 if fails else 0)
