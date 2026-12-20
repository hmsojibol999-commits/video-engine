import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from evidence import fuse, text_of, MAX_LINES

fails = 0


def check(label, cond):
    global fails
    print(("PASS " if cond else "FAIL ") + label)
    if not cond:
        fails += 1


report = {"findings": [{"kind": "black", "start": 5.0, "end": 5.6, "text": "black picture 5.0-5.6 s"},
                       {"kind": "blurry", "start": 2.0, "end": 3.0, "text": "picture may be blurry (UNSURE: far less detail)"}],
          "scenes": [4.0], "transitions": [{"t": 4.0, "score": 9.1}],
          "sounds": [{"tag": "music", "start": 0.0, "end": 8.0, "score": 0.9, "unsure": False},
                     {"tag": "noise", "start": 6.0, "end": 7.0, "score": 0.3, "unsure": True}]}
picks = {"picks": [{"t": 4.05, "why": "cut"}, {"t": 9.0, "why": "even"}]}
sensors = {"results": [
    {"t": 4.05, "palette": {"colours": [{"hex": "#e02020", "share": 0.6}]}, "luma": {"mean": 30.0, "std": 10.0, "note": "dark, flat (little contrast)"},
     "motion": {"note": "picture moves left (-3.1% of width) UNSURE: weak match"},
     "text": {"lines": [{"text": "Hello", "conf": 70.0, "unsure": True}, {"text": "World", "conf": 95.0, "unsure": False}]}},
    {"t": 7.0, "error": "frame could not be read"}]}
timeline = {"timings": [{"start": 0.35, "end": 3.0, "text": "Hello there"}], "cues": [{"at": 1.0, "name": "whoosh"}]}

items = fuse(report, picks, sensors, timeline)
ts = [i["t"] for i in items]
check("sorted by time", ts == sorted(ts))
check("every item has source, kind, text, status", all({"source", "kind", "text", "status"} <= set(i) for i in items))
check("statuses are only measured or unsure", {i["status"] for i in items} <= {"measured", "unsure"})
by = lambda kind: [i for i in items if i["kind"] == kind]
check("black is measured", by("black")[0]["status"] == "measured")
check("UNSURE text makes it unsure", by("blurry")[0]["status"] == "unsure")
check("weak sound tag is unsure", [i["status"] for i in by("sound")] == ["measured", "unsure"])
check("voice and sfx come from render_html", by("voice")[0]["source"] == "render_html" and by("sfx")[0]["source"] == "render_html")
check("ocr lines keep their own status", [i["status"] for i in by("on_screen_text")] == ["unsure", "measured"])
check("dark note is kept, normal would be skipped", len(by("brightness")) == 1)
check("weak motion is unsure", by("motion")[0]["status"] == "unsure")
check("sensor error is skipped", all(i["t"] != 7.0 for i in items))
check("item near a picked frame points to it", by("cut")[0].get("frame") == 4.05)
check("far item has no frame", "frame" not in by("black")[0])
check("frames are listed to look at", len(by("frame")) == 2)
check("missing inputs are fine", fuse() == [] and len(fuse(report)) > 0)

txt = text_of(items)
check("text names counts and the meaning warning", "EVIDENCE" in txt and "NOT here" in txt)
check("text is capped", "more in evidence.json" in text_of([dict(items[0], t=float(n)) for n in range(MAX_LINES + 5)]))
check("empty text", text_of([]) == "evidence: nothing measured")

print("FAILS:", fails)
sys.exit(1 if fails else 0)
