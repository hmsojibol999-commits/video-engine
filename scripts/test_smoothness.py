#!/usr/bin/env python3
"""Unit test for the smoothness check in scripts/analyze_media.py (task T2). Pure: no ffmpeg. Run: python scripts/test_smoothness.py"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze_media as A  # noqa: E402

fails = []


def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  {info}"))
    if not ok:
        fails.append(name)


moving = np.full(119, 3.0)                       # 120 frames, every frame different
r = A.repeat_stats(moving, 60)
check("all frames different: ratio 0, no runs", r and r["repeat_ratio"] == 0 and r["runs"] == [] and r["longest_s"] == 0.0, r)

d = np.full(119, 3.0)
d[40:60] = 0.0                                   # frames 40..60 identical (21 frames)
r = A.repeat_stats(d, 60)
check("one repeat of 21 frames is found with its time", len(r["runs"]) == 1 and r["runs"][0]["frames"] == 20
      and abs(r["runs"][0]["start"] - 40 / 60) < 0.01 and abs(r["longest_s"] - 21 / 60) < 0.01, r)
check("ratio counts the repeated entries", abs(r["repeat_ratio"] - 20 / 119) < 0.001, r)

d = np.full(119, 3.0)
d[10::2] = 0.0                                   # every second frame repeated: 30 fps content at 60 fps
r = A.repeat_stats(d, 60)
check("regular cadence: high ratio, no long run listed", r["repeat_ratio"] > 0.4 and r["runs"] == [], r)

d = np.full(119, 3.0)
d[5:11] = 0.1                                    # tiny noise is still the same picture
check("noise under the threshold counts as repeat", A.repeat_stats(d, 60)["longest_s"] > 0, A.repeat_stats(d, 60))

check("too short: None, no crash", A.repeat_stats([1.0], 60) is None and A.repeat_stats([], 60) is None)
check("fps 0: None", A.repeat_stats(moving, 0) is None)

steady = [i / 60 for i in range(120)]
j = A.jitter_stats(steady)
check("steady 60 fps: median 16.67 ms, no late frames", j and abs(j["median_ms"] - 16.67) < 0.01 and j["late"] == 0 and j["hitches"] == [], j)

hitch = [i / 60 for i in range(60)] + [60 / 60 + 0.1 + i / 60 for i in range(60)]   # a 100 ms gap in the middle
j = A.jitter_stats(hitch)
check("a 100 ms gap is a late frame and a hitch with its time", j["late"] == 1 and len(j["hitches"]) == 1 and abs(j["hitches"][0] - 1.1) < 0.02 and j["max_ms"] > 100, j)

check("unsorted times work", A.jitter_stats(steady[::-1])["late"] == 0)
check("under 3 frames: None", A.jitter_stats([0.0, 0.1]) is None)
check("all equal times: None, no crash", A.jitter_stats([1.0, 1.0, 1.0, 1.0]) is None)

# T3: transition_peaks
base = np.full(299, 0.05)                        # 300 frames at 60 fps, almost still
cut = base.copy(); cut[149] = 40.0               # hard cut between frame 149 and 150
r = A.transition_peaks(cut, 60)
check("hard cut found at its exact time", len(r) == 1 and abs(r[0]["t"] - 150 / 60) < 0.02, r)
fade = base.copy(); fade[100:136] = 2.0          # 36 frame crossfade
r = A.transition_peaks(fade, 60)
check("crossfade found inside its span", len(r) == 1 and 100 / 60 <= r[0]["t"] <= 136 / 60, r)
both = cut.copy(); both[240:270] = 2.0
r = A.transition_peaks(both, 60)
check("two events: both found, sorted by time", len(r) == 2 and r[0]["t"] < r[1]["t"] and abs(r[0]["t"] - 2.5) < 0.02, r)
close = base.copy(); close[100] = 40.0; close[110] = 40.0
check("two cuts 10 frames apart are one pick", len(A.transition_peaks(close, 60)) == 1)
check("still picture: no transition", A.transition_peaks(base, 60) == [])
check("constant motion: no transition", A.transition_peaks(np.full(299, 3.0), 60) == [])
check("transition_peaks short or fps 0: empty, no crash", A.transition_peaks([1.0], 60) == [] and A.transition_peaks(cut, 0) == [] and A.transition_peaks([], 60) == [])
many = np.full(899, 0.05)                        # 900 frames, a cut every 100 frames
for k in range(20, 890, 100):
    many[k] = 40.0
check("never more than 4 picks", len(A.transition_peaks(many, 60)) == 4, A.transition_peaks(many, 60))

# findings_of and text_of carry it through
report = {"probe": {"duration": 5.0, "audio": None, "video": {"duration": 5.0}}, "loudness": None, "silence": [],
          "clipping": {"spans": [], "peak_dbfs": -3, "clipped_samples": 0}, "black": [], "frozen": [], "blurry": [], "offset": 0.0,
          "smooth": {"repeat": {"frames": 300, "repeat_ratio": 0.1, "longest_s": 0.35, "longest_at": 1.0,
                                "runs": [{"start": 1.0, "end": 1.35, "frames": 20}]},
                     "timing": {"median_ms": 16.67, "jitter_ms": 2.1, "max_ms": 120.0, "late": 1, "hitches": [3.0]}}}
f = A.findings_of(report)
kinds = [x["kind"] for x in f]
check("findings_of lists repeated_frames and frame_hitch", kinds == ["repeated_frames", "frame_hitch"] and "UNSURE" in f[0]["text"], f)

report["frozen"] = [{"start": 0.9, "end": 1.4}]
check("a repeat inside a frozen span is not reported twice", [x["kind"] for x in A.findings_of(report)] == ["frozen", "frame_hitch"])   # frozen reports the span once; repeated_frames is dropped

shifted = A.shift_smooth(report["smooth"], 10.0)
check("zoom offset shifts runs, longest_at and hitches", shifted["repeat"]["runs"][0]["start"] == 11.0 and shifted["repeat"]["longest_at"] == 11.0 and shifted["timing"]["hitches"] == [13.0], shifted)
check("shift does not change the original", report["smooth"]["repeat"]["runs"][0]["start"] == 1.0)

report.pop("smooth")
check("old report without smooth still works", A.findings_of(report) == [] or all(x["kind"] not in ("repeated_frames", "frame_hitch") for x in A.findings_of(report)))

print("FAILED: " + str(fails) if fails else "ALL PASS")
sys.exit(1 if fails else 0)
