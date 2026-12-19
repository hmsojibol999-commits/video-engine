#!/usr/bin/env python3
"""Design tokens and checks for video pages (planning/QC helper, NOT a template or a render builder).

Usage (python only, no packages):
  python scripts/design_check.py tokens                 palettes, type pairs, grid, safe areas
  python scripts/design_check.py contrast FG BG [large] contrast ratio of two hex colours (WCAG)
  python scripts/design_check.py safe W H [boxes.json]  safe area for a canvas; check boxes against it
  python scripts/design_check.py variety scenes.json    scene-variety check

boxes.json: [{"name":"title","x":80,"y":300,"w":900,"h":200,"size":110,"fg":"#fff","bg":"#0f172a"}]  (size, fg, bg optional)
scenes.json: [{"layout":"big-word","palette":"ink"}, ...]
Exit 0 = no problems (warnings may exist), exit 1 = problems.
Safe-area numbers are rules of thumb (not measured against any platform app).
"""
import json
import sys

# name: bg, fg (text), accent, accent2, warn. Fonts below are installed in the render image (docker/render/Dockerfile).
PALETTES = {
    "ink": {"bg": "#0f172a", "fg": "#f8fafc", "accent": "#38bdf8", "accent2": "#fbbf24", "warn": "#f87171"},
    "paper": {"bg": "#faf7f0", "fg": "#1f2937", "accent": "#c2410c", "accent2": "#0f766e", "warn": "#b91c1c"},
    "sunrise": {"bg": "#3b0764", "fg": "#fff7ed", "accent": "#fb923c", "accent2": "#fde047", "warn": "#fb7185"},
    "forest": {"bg": "#052e16", "fg": "#ecfdf5", "accent": "#4ade80", "accent2": "#fcd34d", "warn": "#fca5a5"},
    "candy": {"bg": "#fff1f2", "fg": "#4c0519", "accent": "#be185d", "accent2": "#0e7490", "warn": "#b91c1c"},
    "noir": {"bg": "#111111", "fg": "#f5f5f5", "accent": "#ef4444", "accent2": "#a3a3a3", "warn": "#facc15"},
    "ocean": {"bg": "#0c4a6e", "fg": "#f0f9ff", "accent": "#fde68a", "accent2": "#67e8f9", "warn": "#fda4af"},
    "sand": {"bg": "#fef3c7", "fg": "#292524", "accent": "#9a3412", "accent2": "#166534", "warn": "#991b1b"},
}
# (heading font, body font). Bangla text: Noto Sans Bengali as the body or fallback.
TYPE_PAIRS = [
    ("Montserrat", "Inter"),
    ("Bebas Neue", "Inter"),
    ("Space Grotesk", "IBM Plex Sans"),
    ("Sora", "Manrope"),
    ("IBM Plex Serif", "Inter"),
    ("Quicksand", "Lato"),
]
# Sizes in px at 1080 wide (scale by width / 1080).
TYPE_SCALE = {"headline": (96, 140), "sub": (48, 64), "body_min": 40, "caption_min": 44}
SIDE_MARGIN = 80
TEXT_AA, LARGE_AA = 4.5, 3.0
LARGE_PX = 56  # at 1080 wide: text this big counts as large text


def _rgb(h):
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) != 6:
        raise ValueError(f"bad colour {h!r}")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def luminance(h):
    def lin(c):
        c /= 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(v) for v in _rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(fg, bg):
    a, b = luminance(fg), luminance(bg)
    hi, lo = max(a, b), min(a, b)
    return round((hi + 0.05) / (lo + 0.05), 2)


def contrast_ok(fg, bg, large=False):
    return contrast(fg, bg) >= (LARGE_AA if large else TEXT_AA)


def safe_rect(w, h):
    """(x0, y0, x1, y1) where key content should stay. 9:16 keeps top and bottom free for app buttons and captions."""
    side = round(SIDE_MARGIN * w / 1080) if w <= h else round(96 * w / 1920)
    if h > w * 1.4:  # tall (9:16)
        top, bottom = round(h * 0.10), round(h * 0.17)
    else:
        top = bottom = side
    return side, top, w - side, h - bottom


def check_boxes(w, h, boxes):
    problems = []
    x0, y0, x1, y1 = safe_rect(w, h)
    scale = min(w, h) / 1080.0 if w <= h else w / 1920.0 * 1.0
    for i, b in enumerate(boxes):
        name = b.get("name", f"box {i + 1}")
        try:
            bx, by, bw, bh = (float(b[k]) for k in ("x", "y", "w", "h"))
        except (KeyError, TypeError, ValueError):
            problems.append(f"{name}: x, y, w, h must be numbers")
            continue
        if bw <= 0 or bh <= 0:
            problems.append(f"{name}: w and h must be above 0")
            continue
        if bx < x0 or by < y0 or bx + bw > x1 or by + bh > y1:
            problems.append(f"{name}: outside safe area {x0},{y0}-{x1},{y1}")
        size = b.get("size")
        if isinstance(size, (int, float)) and size < TYPE_SCALE["body_min"] * scale:
            problems.append(f"{name}: text {size}px is small (min about {round(TYPE_SCALE['body_min'] * scale)}px here)")
        if b.get("fg") and b.get("bg"):
            large = isinstance(size, (int, float)) and size >= LARGE_PX * scale
            r = contrast(b["fg"], b["bg"])
            if r < (LARGE_AA if large else TEXT_AA):
                problems.append(f"{name}: contrast {r} too low (need {LARGE_AA if large else TEXT_AA})")
    return problems


def variety(scenes):
    """Returns warnings: same layout twice in a row, one layout used more than 40% (4+ scenes), one palette for 4+ scenes."""
    warns = []
    if not isinstance(scenes, list):
        return ["scenes must be a list"]
    layouts = [s.get("layout") for s in scenes if isinstance(s, dict)]
    for i in range(1, len(layouts)):
        if layouts[i] and layouts[i] == layouts[i - 1]:
            warns.append(f"scenes {i} and {i + 1}: same layout '{layouts[i]}' in a row")
    named = [x for x in layouts if x]
    if len(named) >= 4:
        for lay in set(named):
            if named.count(lay) / len(named) > 0.4:
                warns.append(f"layout '{lay}' is {named.count(lay)} of {len(named)} scenes: vary it")
    pals = [s.get("palette") for s in scenes if isinstance(s, dict) and s.get("palette")]
    if len(pals) >= 4 and len(set(pals)) == 1:
        warns.append(f"all {len(pals)} scenes use palette '{pals[0]}': change it per chapter")
    return warns


def _load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 1
    cmd = argv[1]
    if cmd == "tokens":
        print(json.dumps({"palettes": PALETTES, "type_pairs": TYPE_PAIRS, "type_scale": TYPE_SCALE,
                          "side_margin": SIDE_MARGIN, "safe_1080x1920": safe_rect(1080, 1920),
                          "safe_1920x1080": safe_rect(1920, 1080)}, indent=1))
        return 0
    if cmd == "contrast" and len(argv) >= 4:
        large = len(argv) > 4 and argv[4] == "large"
        r = contrast(argv[2], argv[3])
        ok = contrast_ok(argv[2], argv[3], large)
        print(f"contrast {r} -> {'OK' if ok else 'TOO LOW'} ({'large' if large else 'normal'} text)")
        return 0 if ok else 1
    if cmd == "safe" and len(argv) >= 4:
        w, h = int(argv[2]), int(argv[3])
        print("safe area x0,y0,x1,y1 =", safe_rect(w, h))
        if len(argv) > 4:
            probs = check_boxes(w, h, _load(argv[4]))
            for p in probs:
                print("PROBLEM", p)
            return 1 if probs else 0
        return 0
    if cmd == "variety" and len(argv) >= 3:
        warns = variety(_load(argv[2]))
        for w in warns:
            print("WARN", w)
        if not warns:
            print("variety OK")
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
