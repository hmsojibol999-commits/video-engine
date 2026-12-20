#!/usr/bin/env python3
"""Photo parallax (project video-editor-engine, task 14). Runs in the render image + pip rembg (see CAPABILITIES: background removal).

Usage: photo_parallax.py PHOTO OUT.mp4 [--dur 4] [--size 1080x1920] [--fps 30] [--fg-zoom 1.22] [--bg-zoom 1.04]
                         [--focus 0.5,0.45] [--blur 14] [--cutout CUT.png]
Makes a 2.5D move from ONE photo: rembg cuts the subject out, the photo with that subject painted out (blurred) is the background, the cutout is
the foreground. Both zoom toward the focus point, the foreground faster, so the subject separates from the background.
Use OUT.mp4 as a normal clip in an edit_run.py plan. --cutout reuses an existing transparent PNG (skips rembg).
Photos with no clear subject give a weak effect (rembg decides what the subject is). Not a template: you choose zoom, focus, blur.
"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter, ImageOps


def die(message):
    sys.exit("photo_parallax error: " + message)


def rng(value, name, lo, hi):
    if not lo <= value <= hi:
        die(f"{name} must be {lo} to {hi}, got {value}")
    return value


def fill_hole(photo, cut):
    """Paint over the subject (the cutout's alpha, widened a little) with colours from around it, so the blurred
    background keeps no ghost. Pull-push fill: average down until no gap is left, then fill back up."""
    alpha = cut.convert("RGBA").getchannel("A").resize(photo.size)
    grow = max(2, round(max(photo.size) * 0.008))
    hole = alpha.point(lambda v: 255 if v > 16 else 0).filter(ImageFilter.GaussianBlur(grow)).point(lambda v: 255 if v > 8 else 0)
    keep = 1.0 - np.asarray(hole, np.float32) / 255.0
    if keep.max() == 0:
        return photo  # the cutout covers everything: nothing to fill from
    rgb = np.asarray(photo.convert("RGB"), np.float32)

    def resize(a, size, how):
        return np.asarray(Image.fromarray(a.astype(np.float32)).resize(size, how), np.float32)

    levels = [(keep, [rgb[..., i] * keep for i in range(3)])]
    while max(levels[-1][0].shape) > 1:
        w, cs = levels[-1]
        size = ((w.shape[1] + 1) // 2, (w.shape[0] + 1) // 2)
        levels.append((resize(w, size, Image.BOX), [resize(c, size, Image.BOX) for c in cs]))
    w, cs = levels.pop()
    filled = [c / np.maximum(w, 1e-6) for c in cs]
    for w, cs in reversed(levels):
        size = (w.shape[1], w.shape[0])
        filled = [c + (1.0 - w) * resize(f, size, Image.BILINEAR) for c, f in zip(cs, filled)]
    return Image.fromarray(np.clip(np.stack(filled, -1) + 0.5, 0, 255).astype(np.uint8))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("photo")
    ap.add_argument("out")
    ap.add_argument("--dur", type=float, default=4.0)
    ap.add_argument("--size", default="1080x1920")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--fg-zoom", type=float, default=1.22)
    ap.add_argument("--bg-zoom", type=float, default=1.04)
    ap.add_argument("--focus", default="0.5,0.45")
    ap.add_argument("--blur", type=int, default=14)
    ap.add_argument("--cutout")
    a = ap.parse_args()
    try:
        W, H = (int(x) for x in a.size.lower().split("x"))
        fx, fy = (float(x) for x in a.focus.split(","))
    except ValueError:
        die("--size must look like 1080x1920 and --focus like 0.5,0.45")
    if W % 2 or H % 2:
        die("size must be even numbers")
    rng(a.dur, "--dur", 0.5, 60); rng(a.fps, "--fps", 10, 60); rng(a.fg_zoom, "--fg-zoom", 1, 2)
    rng(a.bg_zoom, "--bg-zoom", 1, 2); rng(fx, "focus x", 0, 1); rng(fy, "focus y", 0, 1); rng(a.blur, "--blur", 0, 40)
    if not Path(a.photo).is_file():
        die(f"photo not found: {a.photo}")
    tmp = Path(tempfile.mkdtemp(prefix="parallax"))
    photo = tmp / "photo.png"  # upright copy, so ffmpeg and rembg see the same picture
    ImageOps.exif_transpose(Image.open(a.photo)).convert("RGB").save(photo)
    cut = Path(a.cutout) if a.cutout else tmp / "cut.png"
    if not a.cutout:
        r = subprocess.run([sys.executable, str(Path(__file__).parent / "remove_bg.py"), str(photo), str(cut)],
                           capture_output=True, text=True)
        if r.returncode:
            die("background removal failed (pip install \"rembg[cpu]\" first?): " + (r.stderr or r.stdout).strip()[-300:])
        print(r.stdout.strip().splitlines()[-1])
    plate = tmp / "plate.png"  # the background: the photo with the subject painted out
    fill_hole(Image.open(photo), Image.open(cut)).save(plate)
    S = f"{W * 2}:{H * 2}"
    k = f"(min(t/{a.dur:.3f},1))"
    ease = f"({k}*{k}*(3-2*{k}))"

    def zoomed(z):
        zt = f"(1+({z}-1)*{ease})"
        return (f"scale=w='trunc(iw*{zt}/2)*2':h='trunc(ih*{zt}/2)*2':eval=frame,"
                f"crop={W * 2}:{H * 2}:x='(iw-ow)*{fx}':y='(ih-oh)*{fy}',scale={W}:{H}:flags=lanczos")

    blur = f",boxblur=luma_radius={a.blur}:luma_power=2:chroma_radius={a.blur}:chroma_power=2" if a.blur else ""
    graph = (f"[0:v]scale={S}:force_original_aspect_ratio=increase,crop={S}{blur},{zoomed(a.bg_zoom)}[bg];"
             f"[1:v]format=rgba,scale={S}:force_original_aspect_ratio=increase,crop={S},{zoomed(a.fg_zoom)}[fg];"
             f"[bg][fg]overlay=format=auto,format=yuv420p,setsar=1[v]")
    cmd = ["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", str(a.fps), "-t", f"{a.dur:.3f}", "-i", str(plate),
           "-loop", "1", "-framerate", str(a.fps), "-t", f"{a.dur:.3f}", "-i", str(cut),
           "-filter_complex", graph, "-map", "[v]", "-r", str(a.fps), "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", a.out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        die("ffmpeg failed: " + r.stderr.strip()[-300:])
    print(f"wrote {a.out}: {a.dur}s {W}x{H} @ {a.fps} fps, foreground zoom {a.fg_zoom}, background {a.bg_zoom}")


if __name__ == "__main__":
    main()
