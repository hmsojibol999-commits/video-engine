import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from sensors import palette, luma, global_shift, motion_note, parse_tsv

fails = 0


def check(label, cond):
    global fails
    print(("PASS " if cond else "FAIL ") + label)
    if not cond:
        fails += 1


# palette: half red, half blue
img = np.zeros((90, 160, 3), np.uint8)
img[:, :80] = (255, 0, 0)
img[:, 80:] = (0, 0, 255)
p = palette(img)
check("two colours found", len(p) == 2)
check("shares about half each", all(abs(c["share"] - 0.5) < 0.01 for c in p))
check("red and blue are told apart", {c["hex"] for c in p} == {"#e02020", "#2020e0"})
check("one flat colour = one entry", len(palette(np.full((10, 10, 3), 128, np.uint8))) == 1)

# luma
check("black is dark and flat", "dark" in luma(np.zeros((9, 16, 3), np.uint8))["note"] and "flat" in luma(np.zeros((9, 16, 3), np.uint8))["note"])
check("white is bright", "bright" in luma(np.full((9, 16, 3), 255, np.uint8))["note"])
noise = np.random.default_rng(1).integers(0, 255, (90, 160, 3)).astype(np.uint8)
check("noise is not flat", "flat" not in luma(noise)["note"])

# motion by phase correlation
rng = np.random.default_rng(7)
a = rng.random((90, 160))
b = np.roll(a, (3, -5), axis=(0, 1))
dx, dy, peak = global_shift(a, b)
check("known shift found (dx -5, dy 3)", (dx, dy) == (-5, 3))
check("clean shift has a strong peak", peak > 0.5)
check("same frame = no shift", global_shift(a, a)[:2] == (0, 0))
flat = np.full((90, 160), 100.0)
check("flat frames give a weak peak", global_shift(flat, flat)[2] < 0.2)
check("note says moves left and down", "moves left" in motion_note(-5, 3, 0.9) and "moves down" in motion_note(-5, 3, 0.9))
check("weak peak is UNSURE", "UNSURE" in motion_note(4, 0, 0.05) and "UNSURE" not in motion_note(4, 0, 0.9))
check("tiny shift is still", "no whole-picture shift" in motion_note(1, 0, 0.9))

# OCR parsing
head = "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext"
rows = [head,
        "5\t1\t1\t1\t1\t1\t100\t200\t80\t40\t96.5\tHello",
        "5\t1\t1\t1\t1\t2\t200\t205\t90\t35\t91.0\tworld",
        "5\t1\t2\t1\t1\t1\t50\t500\t60\t30\t65.0\tmaybe",
        "5\t1\t3\t1\t1\t1\t10\t10\t20\t20\t30.0\tnoise",
        "4\t1\t3\t1\t1\t0\t10\t10\t20\t20\t-1\t"]
lines = parse_tsv("\n".join(rows))
check("words of one line are joined", lines[0]["text"] == "Hello world")
check("box covers both words", lines[0]["box"] == [100, 200, 190, 40])
check("low confidence word is dropped", all(l["text"] != "noise" for l in lines))
check("confidence under 80 is UNSURE", [l["unsure"] for l in lines] == [False, True])
check("empty tsv gives nothing", parse_tsv(head) == [] and parse_tsv("") == [])

print("FAILS:", fails)
sys.exit(1 if fails else 0)
