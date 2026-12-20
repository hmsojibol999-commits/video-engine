"""Layout scan for the preview (task 39): text that leaves the picture or the safe area, and boxes whose text is cut.

DOM_JS runs in the page (after seek(t)) and returns visible text boxes. classify() is pure and unit-tested.
Safe-area numbers are rules of thumb (see design_check.py), so those lines are warnings, not errors.
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from design_check import safe_rect  # noqa: E402

DOM_JS = """() => {
  const out = [];
  const W = innerWidth, H = innerHeight;
  for (const el of document.body.querySelectorAll('*')) {
    if (el.closest('[data-render-hide]')) continue;
    const own = Array.from(el.childNodes).filter(n => n.nodeType === 3 && n.textContent.trim()).map(n => n.textContent.trim()).join(' ');
    if (!own) continue;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    let op = 1;
    for (let p = el; p && p !== document.documentElement; p = p.parentElement) op *= parseFloat(getComputedStyle(p).opacity || '1');
    if (op < 0.1) continue;
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) continue;
    const clipped = (cs.overflow !== 'visible') && (el.scrollWidth > el.clientWidth + 2 || el.scrollHeight > el.clientHeight + 2);
    out.push({text: own.slice(0, 40), x: r.left, y: r.top, w: r.width, h: r.height, clipped});
  }
  return {W, H, boxes: out};
}"""

TOL = 2.0


def classify(boxes, w, h):
    """boxes: [{text,x,y,w,h,clipped}] -> list of {kind: off_screen|cut_text|outside_safe, text}. One entry per text and kind."""
    x0, y0, x1, y1 = safe_rect(w, h)
    found, seen = [], set()

    def add(kind, text):
        if (kind, text) not in seen:
            seen.add((kind, text))
            found.append({"kind": kind, "text": text})

    for b in boxes:
        t = str(b.get("text", ""))
        bx, by, bw, bh = b["x"], b["y"], b["w"], b["h"]
        if bx < -TOL or by < -TOL or bx + bw > w + TOL or by + bh > h + TOL:
            add("off_screen", t)
        elif b.get("clipped"):
            add("cut_text", t)
        elif bx < x0 - TOL or by < y0 - TOL or bx + bw > x1 + TOL or by + bh > y1 + TOL:
            add("outside_safe", t)
    return found


def scan(page, seek, times):
    """Run in the preview: seek to each time, collect the DOM boxes, return report lines. Never raises."""
    hits = {}
    shown = set()
    w = h = None
    try:
        for t in times:
            seek(t)
            data = page.evaluate(DOM_JS)
            w, h = data["W"], data["H"]
            shown.update(b.get("text", "") for b in data["boxes"])
            for f in classify(data["boxes"], w, h):
                hits.setdefault((f["kind"], f["text"]), []).append(round(t, 1))
    except Exception as error:
        return [f"layout scan: skipped ({str(error)[:120]})"]
    try:
        from script_check import placeholders
        ph = placeholders(sorted(shown))
        extra = ["placeholder text on screen: " + ("; ".join(f"'{t[:30]}' ({why})" for t, why in ph[:6]) if ph else "none")]
    except Exception as error:
        extra = [f"placeholder check: skipped ({str(error)[:80]})"]
    if not hits:
        return [f"layout scan: {len(times)} moments, no text off screen, cut or outside the safe area"] + extra
    label = {"off_screen": "OFF SCREEN", "cut_text": "CUT TEXT", "outside_safe": "outside safe area (warning)"}
    order = sorted(hits, key=lambda k: (list(label).index(k[0]), k[1]))
    lines = [f"layout scan: {len(times)} moments, {len(hits)} finding(s)"]
    for kind, text in order[:8]:
        ts = hits[(kind, text)]
        lines.append(f"{label[kind]}: '{text}' at {ts[0]}-{ts[-1]} s")
    return lines + extra
