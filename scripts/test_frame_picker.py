import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from frame_picker import candidates, pick, label_of, MIN_GAP

fails = 0


def check(label, cond):
    global fails
    print(("PASS " if cond else "FAIL ") + label)
    if not cond:
        fails += 1


lines = [{"start": 0.35, "end": 3.0, "words": [{"text": "a", "start": 0.35, "end": 0.6}, {"text": "b", "start": 2.5, "end": 3.0}]},
         {"start": 4.0, "end": 6.0, "words": []}]
cues = [{"at": 1.0, "name": "whoosh"}, {"at": 9.0, "name": "pop"}]
c = candidates(8.0, lines, cues, [{"t": 5.0}], [7.0])
whys = [w for _, w in c]
check("line starts and ends found", whys.count("line start") == 2 and whys.count("line end") == 2)
check("sfx beyond the video is dropped", "sfx pop" not in whys and "sfx whoosh" in whys)
check("line without words uses its own times", any(abs(t - 4.08) < 1e-6 for t, _ in c))
check("peaks and cuts become motion and cut", "motion" in whys and "cut" in whys)

p = pick(8.0, c, limit=16)
ts = [x["t"] for x in p]
check("sorted by time", ts == sorted(ts))
check("no two frames closer than the gap", all(b - a >= MIN_GAP - 1e-9 for a, b in zip(ts, ts[1:])))
check("limit respected", len(pick(8.0, c, limit=3)) == 3)
check("strongest reason wins a clash", [x["why"] for x in pick(8.0, [(1.0, "even"), (1.1, "line start")], limit=1)] == ["line start"])
check("empty input fills evenly", len(pick(10.0, [], limit=4)) == 4 and all(x["why"] == "even" for x in pick(10.0, [], limit=4)))
check("fill stops when no room", len(pick(0.4, [], limit=10)) == 0)
check("zero length or limit gives nothing", pick(0, c) == [] and pick(5, c, limit=0) == [])
check("label is safe for drawtext", "'" not in label_of({"t": 1.5, "why": "sfx wh:oo'sh"}) and ":" not in label_of({"t": 1.5, "why": "a:b"}))

print("FAILS:", fails)
sys.exit(1 if fails else 0)
