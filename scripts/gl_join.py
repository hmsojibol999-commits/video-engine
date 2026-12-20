#!/usr/bin/env python3
"""GL transition join (project video-editor-engine, task 13). Runs in the render image (Chromium, ffmpeg, libs).

Usage: gl_join.py A.mp4 B.mp4 OUT.mp4 [--name crosswarp] [--dur 0.8] [--ease linear]
Joins two ALREADY EDITED clips (outputs of edit_run.py: same size, same fps) with a GL Transition (gl-transitions, FX.transition):
the last --dur seconds of A blend into the first --dur seconds of B. Result length = len(A) + len(B) - dur.
Picture: A without its tail + the rendered transition + B without its head. Sound: acrossfade of A and B (when both have sound).
Why a separate step: the transition mixes the FINAL frames of both clips, so it works after zoom, grade, text and fx are done.
A bad call stops with 'gl_join error: ...'.
"""
import argparse
import json
import os
import pathlib
import subprocess
import sys
import tempfile

from playwright.sync_api import sync_playwright

import render_html as rh  # same folder: ORIGIN, extra_libs()


def die(message):
    sys.exit("gl_join error: " + message)


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)],
                       capture_output=True, text=True)
    if r.returncode:
        die(f"cannot read {path}: {r.stderr.strip()[:150]}")
    data = json.loads(r.stdout)
    video = next((s for s in data["streams"] if s["codec_type"] == "video"), None)
    if not video:
        die(f"{path} has no picture")
    num, den = (int(x) for x in video["r_frame_rate"].split("/"))
    return {"w": int(video["width"]), "h": int(video["height"]), "fps": num / den,
            "dur": float(data["format"]["duration"]), "audio": any(s["codec_type"] == "audio" for s in data["streams"])}


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        die(f"ffmpeg failed: {r.stderr.strip()[-300:]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("out")
    ap.add_argument("--name", default="crosswarp")
    ap.add_argument("--dur", type=float, default=0.8)
    ap.add_argument("--ease", default="linear")
    args = ap.parse_args()
    a, b = probe(args.a), probe(args.b)
    if (a["w"], a["h"]) != (b["w"], b["h"]):
        die(f"sizes differ ({a['w']}x{a['h']} and {b['w']}x{b['h']}): render both clips with the same plan size")
    if abs(a["fps"] - b["fps"]) > 0.01:
        die(f"frame rates differ ({a['fps']:.2f} and {b['fps']:.2f}): render both clips with the same plan fps")
    fps, d = a["fps"], args.dur
    if not 0.1 <= d <= 3 or d >= min(a["dur"], b["dur"]):
        die("--dur must be 0.1 to 3 s and shorter than both clips")
    n = round(d * fps)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="gljoin"))
    for side, src, ss in (("a", args.a, a["dur"] - n / fps), ("b", args.b, 0.0)):
        (tmp / side).mkdir()
        run(["ffmpeg", "-v", "error", "-y", "-i", src, "-ss", f"{ss:.4f}", "-vf", f"fps={fps}", "-frames:v", str(n), str(tmp / side / "%04d.png")])
        if len(list((tmp / side).glob("*.png"))) < n:  # a clip a little short: repeat its last frame
            have = sorted((tmp / side).glob("*.png"))
            for i in range(len(have) + 1, n + 1):
                (tmp / side / f"{i:04d}.png").write_bytes(have[-1].read_bytes())
    html = ("<!doctype html><meta charset=utf-8><style>html,body{margin:0;background:#000}canvas{display:block}</style>"
            f'<canvas id=out width={a["w"]} height={a["h"]}></canvas>'
            '<script src="lib/gl-transitions.js"></script><script src="lib/fx-transitions.js"></script><script>'
            "window.DURATION=1;function seek(t){}"
            "async function img(u){const i=new Image();i.src=u;await i.decode();return i}"
            "async function frame(n,k,name,ease){const A=await img('frames/a/'+n+'.png'),B=await img('frames/b/'+n+'.png');"
            "FX.transition(document.getElementById('out'),k,A,B,{name:name,at:0,dur:1,ease:ease});return 1}"
            "</script>")
    page_html = rh.inject(html, [])
    libs = {"lib/toolbox.js": pathlib.Path(rh.__file__).parent / "toolbox.js"}
    if os.environ.get("GSAP_JS"):  # rh.inject adds a gsap script tag when GSAP_JS is set; serve it so nothing is reported blocked
        libs["lib/gsap.js"] = pathlib.Path(os.environ["GSAP_JS"])
    libs.update(rh.extra_libs())
    blocked = []

    def route(r):
        url = r.request.url.split("?")[0].split("#")[0]
        if url == rh.ORIGIN:
            return r.fulfill(body=page_html, content_type="text/html; charset=utf-8")
        rel = url[len(rh.ORIGIN):] if url.startswith(rh.ORIGIN) else ""
        if rel in libs:
            return r.fulfill(path=str(libs[rel]), content_type="text/javascript; charset=utf-8")
        if rel.startswith("frames/") and (tmp / rel[7:]).is_file():
            return r.fulfill(path=str(tmp / rel[7:]), content_type="image/png")
        blocked.append(url[:120])
        return r.abort()

    trans = tmp / "tr.mp4"
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--proxy-server=http://127.0.0.1:9",
                                          "--force-webrtc-ip-handling-policy=disable_non_proxied_udp"])
        context = browser.new_context(viewport={"width": a["w"], "height": a["h"]}, service_workers="block")
        context.route("**/*", route)
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)[:200]))
        page.goto(rh.ORIGIN, wait_until="load")
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "png", "-framerate", str(fps),
                               "-i", "-", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", str(trans)], stdin=subprocess.PIPE)
        try:
            for i in range(n):
                try:
                    page.evaluate("([n,k,name,ease]) => frame(n,k,name,ease)", [f"{i + 1:04d}", i / n, args.name, args.ease])
                except Exception as e:
                    ff.stdin.close(); ff.wait()
                    die(f"transition {args.name!r} failed: {str(e)[:240]} {errors[:2]}")
                ff.stdin.write(page.screenshot(type="png"))
        finally:
            if not ff.stdin.closed:
                ff.stdin.close()
        if ff.wait():
            die("ffmpeg failed while encoding the transition")
        browser.close()
    keep_a, cut_b = a["dur"] - n / fps, n / fps
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", args.a, "-i", str(trans), "-i", args.b]
    graph = (f"[0:v]trim=end={keep_a:.4f},setpts=PTS-STARTPTS,fps={fps}[v0];[1:v]setpts=PTS-STARTPTS,fps={fps}[v1];"
             f"[2:v]trim=start={cut_b:.4f},setpts=PTS-STARTPTS,fps={fps}[v2];[v0][v1][v2]concat=n=3:v=1:a=0[v]")
    maps = ["-map", "[v]"]
    if a["audio"] and b["audio"]:
        graph += f";[0:a]aresample=48000[a0];[2:a]aresample=48000[a2];[a0][a2]acrossfade=d={n / fps:.4f}:c1=tri:c2=tri[a]"
        maps += ["-map", "[a]", "-c:a", "aac", "-b:a", "160k"]
    else:
        print("note: both clips need sound for a sound crossfade; the result has no sound")
    run(cmd + ["-filter_complex", graph] + maps + ["-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", args.out])
    out = probe(args.out)
    want = a["dur"] + b["dur"] - n / fps
    print(f"wrote {args.out}: {out['dur']:.2f}s, planned {want:.2f}s ({'OK' if abs(out['dur'] - want) < 0.15 else 'CHECK'}), "
          f"transition {args.name} {n} frames")
    for u in blocked[:5]:
        print("blocked:", u)


if __name__ == "__main__":
    main()
