import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from layout_scan import classify, scan, DOM_JS

fails = 0


def check(label, cond):
    global fails
    print(("PASS " if cond else "FAIL ") + label)
    if not cond:
        fails += 1


W, H = 1080, 1920
box = lambda t, x, y, w, h, c=False: {"text": t, "x": x, "y": y, "w": w, "h": h, "clipped": c}
check("centered text: nothing", classify([box("hi", 200, 800, 600, 100)], W, H) == [])
check("right edge cut: off_screen", classify([box("wide", 700, 800, 500, 100)], W, H)[0]["kind"] == "off_screen")
check("negative x: off_screen", classify([box("left", -50, 800, 300, 100)], W, H)[0]["kind"] == "off_screen")
check("1px over is not off_screen", all(f["kind"] != "off_screen" for f in classify([box("edge", 100, 800, 981, 100)], W, H)))
check("clipped box: cut_text", classify([box("cut", 200, 800, 600, 100, True)], W, H)[0]["kind"] == "cut_text")
check("top strip: outside_safe", classify([box("top", 200, 20, 600, 60)], W, H)[0]["kind"] == "outside_safe")
check("bottom strip: outside_safe", classify([box("bot", 200, 1800, 600, 60)], W, H)[0]["kind"] == "outside_safe")
check("off_screen wins over safe", len(classify([box("x", -40, 20, 300, 60)], W, H)) == 1)
check("one entry per text and kind", len(classify([box("a", 700, 800, 500, 100)] * 3, W, H)) == 1)
check("landscape ok", classify([box("t", 400, 400, 800, 100)], 1920, 1080) == [])


class FakePage:
    def __init__(self, data):
        self.data = data

    def evaluate(self, js):
        if isinstance(self.data, Exception):
            raise self.data
        return self.data


clean = FakePage({"W": W, "H": H, "boxes": [box("ok", 200, 800, 600, 100)]})
check("scan clean line", "no text off screen" in scan(clean, lambda t: None, [0, 1, 2])[0])
bad = FakePage({"W": W, "H": H, "boxes": [box("big title", 700, 800, 500, 100)]})
r = scan(bad, lambda t: None, [0.0, 1.0, 2.0])
check("scan reports off screen with times", any("OFF SCREEN: 'big title' at 0.0-2.0 s" in x for x in r))
check("scan never raises", "skipped" in scan(FakePage(RuntimeError("boom")), lambda t: None, [0])[0])
check("DOM_JS is a function string", DOM_JS.startswith("() =>"))
print("ALL PASS" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
