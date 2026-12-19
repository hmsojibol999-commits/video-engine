#!/usr/bin/env python3
"""Unit test for scripts/design_check.py. Run: python scripts/test_design_check.py (python only, no packages)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design_check as d  # noqa: E402

fails = []


def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  {info}"))
    if not ok:
        fails.append(name)


# contrast: known WCAG values
check("black on white = 21", d.contrast("#000000", "#ffffff") == 21.0, d.contrast("#000000", "#ffffff"))
check("same colour = 1", d.contrast("#777", "#777777") == 1.0)
check("order does not matter", d.contrast("#123456", "#fedcba") == d.contrast("#fedcba", "#123456"))
check("grey on white fails normal text", not d.contrast_ok("#aaaaaa", "#ffffff"))
check("low contrast passes only as large", d.contrast_ok("#8a8a8a", "#ffffff", True) and not d.contrast_ok("#8a8a8a", "#ffffff"),
      d.contrast("#8a8a8a", "#ffffff"))
try:
    d.contrast("#12", "#fff")
    check("bad colour raises", False)
except ValueError:
    check("bad colour raises", True)

# built-in palettes must pass their own rules
for name, p in d.PALETTES.items():
    check(f"palette {name}: fg on bg >= 4.5", d.contrast(p["fg"], p["bg"]) >= 4.5, d.contrast(p["fg"], p["bg"]))
    for k in ("accent", "accent2", "warn"):
        check(f"palette {name}: {k} on bg >= 3", d.contrast(p[k], p["bg"]) >= 3.0, d.contrast(p[k], p["bg"]))

# safe area
x0, y0, x1, y1 = d.safe_rect(1080, 1920)
check("9:16 safe side 80, top 192, bottom 326", (x0, y0, x1, y1) == (80, 192, 1000, 1594), (x0, y0, x1, y1))
x0, y0, x1, y1 = d.safe_rect(1920, 1080)
check("16:9 safe margin 96 on all sides", (x0, y0, x1, y1) == (96, 96, 1824, 984), (x0, y0, x1, y1))

ok_box = {"name": "title", "x": 100, "y": 300, "w": 800, "h": 200, "size": 110, "fg": "#f8fafc", "bg": "#0f172a"}
check("good box has no problems", d.check_boxes(1080, 1920, [ok_box]) == [])
check("box too far right", any("outside safe" in p for p in d.check_boxes(1080, 1920, [dict(ok_box, x=400)])))
check("box in bottom app zone", any("outside safe" in p for p in d.check_boxes(1080, 1920, [dict(ok_box, y=1500)])))
check("small text flagged", any("small" in p for p in d.check_boxes(1080, 1920, [dict(ok_box, size=30)])))
check("low contrast flagged", any("contrast" in p for p in d.check_boxes(1080, 1920, [dict(ok_box, fg="#999999", bg="#aaaaaa")])))
check("large text allowed lower contrast", d.check_boxes(1080, 1920, [dict(ok_box, size=120, fg="#8a8a8a", bg="#ffffff")]) == [])
check("missing number flagged", any("numbers" in p for p in d.check_boxes(1080, 1920, [{"name": "x"}])))
check("zero size flagged", any("above 0" in p for p in d.check_boxes(1080, 1920, [dict(ok_box, w=0)])))

# variety
check("varied scenes have no warnings", d.variety([{"layout": a, "palette": p} for a, p in
      [("big", "ink"), ("split", "ink"), ("chart", "paper"), ("quote", "paper")]]) == [])
check("same layout in a row", any("in a row" in w for w in d.variety([{"layout": "a"}, {"layout": "a"}])))
check("one layout too often", any("vary it" in w for w in d.variety([{"layout": x} for x in ["a", "b", "a", "c", "a"]])))
check("one palette for all scenes", any("change it per chapter" in w for w in d.variety(
      [{"layout": x, "palette": "ink"} for x in "abcd"])))
check("not a list", d.variety({}) == ["scenes must be a list"])

if fails:
    print(f"{len(fails)} FAILED: {fails}")
    sys.exit(1)
print("ALL PASS")
