"""Test for shot_voice (standard library only): python scripts/test_shot_voice.py"""
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import shot_voice as sv

# stub voice has the VOICE shape and rising, non-overlapping times
v = sv.stub_voice()
assert len(v) == 4 and all(len(line["words"]) == 6 for line in v)
for line in v:
    assert line["start"] < line["end"] and line["text"].split() == [w["text"] for w in line["words"]]
    assert all(a["end"] > a["start"] and b["start"] >= a["end"] for a, b in zip(line["words"], line["words"][1:]))
assert all(a["end"] < b["start"] for a, b in zip(v, v[1:]))
assert v[-1]["end"] > 8  # a page can build DURATION = VOICE.at(-1).end + 1.5

# which pages get the stub
assert sv.is_video_page("<script>const DURATION=5; function seek(t){}</script>")
assert not sv.is_video_page("<html><h1>My site</h1></html>")
assert not sv.is_video_page("<script>window.VOICE = []; const DURATION=5; function seek(t){}</script>")

# injection: after <head>, before the page's own scripts; data parses back; a '<' in text cannot close the script
page = "<!doctype html><html><head><title>t</title><script>const DURATION=5;</script></head><body></body></html>"
out = sv.inject(page, "http://127.0.0.1:1/", gsap=True)
assert out.index("window.VOICE=") < out.index("const DURATION")
assert out.index("lib/toolbox.js") < out.index("lib/gsap.js") < out.index("const DURATION")
assert out.count("<head>") == 1 and out.endswith("</body></html>")
raw = re.search(r"window\.VOICE=(.*?);window\.SFX", out, re.S).group(1)
assert json.loads(raw) == v
odd = sv.inject("<head></head>", "http://x/", voice=[{"text": "</script><b>", "start": 0, "end": 1, "words": []}])
assert "</script><b>" not in odd.split("window.VOICE=")[1].split("window.SFX")[0]
assert sv.inject("plain text", "http://x/").startswith("<meta")

# libs: toolbox always; GSAP only when GSAP_JS is set; no path escape from libs.json
assert "lib/toolbox.js" in sv.libs({}) and "lib/gsap.js" not in sv.libs({})
assert sv.libs({"GSAP_JS": "/x/gsap.js"})["lib/gsap.js"] == pathlib.Path("/x/gsap.js")
assert sv.libs({"LIBS_DIR": "/nonexistent"}).keys() >= {"lib/toolbox.js"}

print("shot_voice tests ok")
