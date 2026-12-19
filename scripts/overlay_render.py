#!/usr/bin/env python3
"""Alpha overlay renderer (project video-editor-engine, task 11). Runs in the render image (Chromium, ffmpeg).

Usage: overlay_render.py PAGE.html OUT.webm [--size 1080x1920] [--fps 30] [--scale 1]
Renders a seek(t) page (same contract as render_html: DURATION and seek(t), FX toolbox and lib/*.js available)
with a TRANSPARENT background into a VP9 video with alpha (yuva420p). Use it in an edit plan as
"overlays":[{"src":"<media key of the .webm>", "at": seconds}] (edit_run.py).
No voice, no audio. Frames are drawn one by one in one browser, so the same t always gives the same frame.
"""
import argparse
import mimetypes
import os
import pathlib
import subprocess
import sys
import time

from playwright.sync_api import sync_playwright

import render_html as rh  # same folder: inject(), extra_libs(), ORIGIN

MAX_SECONDS = 120


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html")
    ap.add_argument("out")
    ap.add_argument("--size", default="1080x1920")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--scale", type=int, default=1)
    args = ap.parse_args()
    try:
        width, height = (int(x) for x in args.size.lower().split("x"))
    except ValueError:
        sys.exit("--size must look like 1080x1920")
    if not (64 <= width <= 4096 and 64 <= height <= 4096 and 5 <= args.fps <= 60 and args.scale in (1, 2)):
        sys.exit("bad size, fps or scale")
    html = rh.inject(pathlib.Path(args.html).read_text(encoding="utf-8"), [])
    here = pathlib.Path(rh.__file__).parent
    libs = {"lib/toolbox.js": here / "toolbox.js"}
    if os.environ.get("GSAP_JS"):
        libs["lib/gsap.js"] = pathlib.Path(os.environ["GSAP_JS"])
    libs.update(rh.extra_libs())
    blocked, errors = [], []

    def route(r):
        url = r.request.url.split("?")[0].split("#")[0]
        if url == rh.ORIGIN:
            return r.fulfill(body=html, content_type="text/html; charset=utf-8")
        rel = url[len(rh.ORIGIN):] if url.startswith(rh.ORIGIN) else ""
        if rel in libs:
            return r.fulfill(path=str(libs[rel]), content_type="text/javascript; charset=utf-8")
        blocked.append(url[:120])
        return r.abort()

    started = time.time()
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--proxy-server=http://127.0.0.1:9",
                                          "--force-webrtc-ip-handling-policy=disable_non_proxied_udp"])
        context = browser.new_context(viewport={"width": width, "height": height},
                                      device_scale_factor=args.scale, service_workers="block")
        context.route("**/*", route)
        context.route_web_socket("**/*", lambda ws: ws.close())
        page = context.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)[:200]))
        page.goto(rh.ORIGIN, wait_until="load")
        page.add_style_tag(content="html,body{background:transparent!important}[data-render-hide]{display:none!important}")
        page.evaluate("() => document.fonts.ready.then(() => true)")
        info = page.evaluate("() => ({d: typeof DURATION === 'number' ? DURATION : null, s: typeof seek === 'function'})")
        if not info["s"] or not info["d"] or not 0 < info["d"] <= MAX_SECONDS:
            sys.exit(f"page must define DURATION (0-{MAX_SECONDS}) and seek(t). Page errors: {errors[:3]}")
        duration, frames = info["d"], round(info["d"] * args.fps)
        scale_filter = ["-vf", f"scale={width}:{height}:flags=lanczos"] if args.scale > 1 else []
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "png",
                               "-framerate", str(args.fps), "-i", "-"] + scale_filter +
                              ["-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-auto-alt-ref", "0", "-b:v", "0",
                               "-crf", "26", "-row-mt", "1", args.out], stdin=subprocess.PIPE)
        try:
            for n in range(frames):
                page.evaluate("t => seek(t)", min(n / args.fps, duration - 0.001))
                ff.stdin.write(page.screenshot(type="png", omit_background=True))
        finally:
            ff.stdin.close()
        if ff.wait():
            sys.exit("ffmpeg failed while encoding the overlay")
        browser.close()
    secs = time.time() - started
    print(f"wrote {args.out}: {frames} frames, {duration:.2f}s, {args.size} @ {args.fps} fps, {secs:.1f}s to render")
    for e in errors[:5]:
        print("page error:", e)
    for u in blocked[:5]:
        print("blocked:", u)


if __name__ == "__main__":
    main()
