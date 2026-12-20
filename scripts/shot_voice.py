"""Screenshots of video pages (render_html pages). Standard library only.

The render engine puts window.VOICE, window.SFX, the toolbox (FX) and GSAP in front of the page's scripts.
`screenshot` did not, so a page that reads VOICE or FX failed (GAPS 2026-12-13). Here the same things are
put in front for the screenshot, with a STUB voice: made-up line and word times. A screenshot then shows
layout and motion, never real speech timing.
"""
import json
import os
import pathlib
import re

HERE = pathlib.Path(__file__).parent
NOTE = "voice stub injected (made-up timings: 4 lines x 6 words, 0.45 s a word; real timing is NOT checked)"


def stub_voice(lines=4, words=6, step=0.45, gap=0.4):
    """VOICE-shaped list: [{start,end,text,words:[{text,start,end}]}] with made-up times."""
    out, t = [], 0.5
    for _ in range(lines):
        ws = [{"text": f"word{j + 1}", "start": round(t + j * step, 3), "end": round(t + (j + 1) * step - 0.05, 3)}
              for j in range(words)]
        out.append({"start": ws[0]["start"], "end": ws[-1]["end"], "text": " ".join(w["text"] for w in ws), "words": ws})
        t = ws[-1]["end"] + gap
    return out


def is_video_page(html):
    """A render_html page: defines DURATION and seek, and does not set window.VOICE itself."""
    return "DURATION" in html and "seek" in html and not re.search(r"window\.VOICE\s*=", html)


def libs(env=None):
    """lib/<name>.js files a video page may load: same set as render_html (toolbox, fx-*.js, GSAP, libs.json)."""
    env = os.environ if env is None else env
    found = {"lib/toolbox.js": HERE / "toolbox.js"}
    if env.get("GSAP_JS"):
        found["lib/gsap.js"] = pathlib.Path(env["GSAP_JS"])
    for wrapper in sorted(HERE.glob("fx-*.js")):
        found[f"lib/{wrapper.stem}.js"] = wrapper
    base = env.get("LIBS_DIR")
    manifest = HERE / "libs.json"
    if base and manifest.is_file():
        for name, rel in json.loads(manifest.read_text(encoding="utf-8")).items():
            path = pathlib.Path(base) / rel
            if ".." not in rel and path.is_file():
                found[f"lib/{name}.js"] = path
    return found


def inject(html, origin, gsap=False, voice=None):
    """Same placement as render_html.inject: right after <head>, before the page's own scripts."""
    data = json.dumps(stub_voice() if voice is None else voice, ensure_ascii=False).replace("<", "\\u003c")
    tags = (f'<meta charset="utf-8"><script>window.VOICE={data};window.SFX=[];</script>'
            f'<script src="{origin}lib/toolbox.js"></script>')
    if gsap:
        tags += f'<script src="{origin}lib/gsap.js"></script>'
    for pattern in (r"<head[^>]*>", r"<html[^>]*>", r"<!doctype[^>]*>"):
        found = re.search(pattern, html, re.IGNORECASE)
        if found:
            return html[:found.end()] + tags + html[found.end():]
    return tags + html
