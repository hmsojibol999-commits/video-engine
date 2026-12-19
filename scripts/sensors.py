#!/usr/bin/env python3
"""CPU sensors for a video (task A3, project av-intelligence-engine): colour, brightness, global motion, on-screen text.

Usage: python scripts/sensors.py VIDEO OUTDIR [--picks picks.json | --times 1,2.5,4] [--lang eng]
Writes OUTDIR/sensors.json and prints one line per sensor result. numpy + ffmpeg; OCR also needs the tesseract program (optional).
Every result names its source and is MEASURED. Weak ones carry UNSURE. Nothing here says what a picture MEANS (no CLIP, no detector:
those need big model downloads and are listed in GAPS.md).
- palette: 4-level colour bins (64 colours) of one frame, top colours with their share.
- luma: mean and spread of brightness (dark / bright / flat notes).
- motion: whole-picture shift between the frame and the one 0.2 s later (phase correlation). Finds pans and slides. Zoom, rotation and
  moving objects are NOT measured: a zoom reads as 'still' or UNSURE.
- text: words tesseract read, kept only at confidence 60 or more; lower is dropped, a line under 80 is UNSURE. Bangla needs the ben language file: not verified.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

SIZE = (160, 90)         # w, h of the frames used for colour, brightness and motion
GAP = 0.2                # s between the two frames of a motion measure
MOVE_PX = 2.0            # a shift smaller than this (in 160 px scale) counts as still
PEAK_SURE = 0.2          # phase-correlation peak below this = UNSURE
OCR_MIN_CONF, OCR_SURE = 60, 80


def palette(rgb, k=4):
    """Pure. Top k colours of an HxWx3 uint8 picture: [{hex, share}]. Colours are the centres of 4x4x4 bins."""
    q = (np.asarray(rgb, dtype=np.uint8) // 64).reshape(-1, 3).astype(np.int64)
    code = q[:, 0] * 16 + q[:, 1] * 4 + q[:, 2]
    counts = np.bincount(code, minlength=64)
    total = int(counts.sum()) or 1
    out = []
    for c in np.argsort(-counts)[:k]:
        if counts[c] == 0:
            break
        r, g, b = (c // 16) * 64 + 32, ((c // 4) % 4) * 64 + 32, (c % 4) * 64 + 32
        out.append({"hex": f"#{r:02x}{g:02x}{b:02x}", "share": round(counts[c] / total, 3)})
    return out


def luma(rgb):
    """Pure. Mean and spread of brightness (0-255) with a short note."""
    a = np.asarray(rgb, dtype=np.float64)
    y = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
    mean, std = float(y.mean()), float(y.std())
    note = "dark" if mean < 50 else "bright" if mean > 200 else "normal"
    if std < 20:
        note += ", flat (little contrast)"
    return {"mean": round(mean, 1), "std": round(std, 1), "note": note}


def global_shift(a, b):
    """Pure. How far the whole picture moved from gray frame a to gray frame b: (dx, dy, peak) in pixels, by phase correlation.
    dx > 0 = content moved right, dy > 0 = content moved down. peak near 1 = a clean shift; near 0 = no texture or no single shift."""
    a = np.asarray(a, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    a = a - a.mean()
    b = b - b.mean()
    cross = np.fft.fft2(b) * np.conj(np.fft.fft2(a))
    r = np.fft.ifft2(cross / (np.abs(cross) + 1e-9)).real
    iy, ix = np.unravel_index(int(np.argmax(r)), r.shape)
    h, w = r.shape
    dy = iy - h if iy > h // 2 else iy
    dx = ix - w if ix > w // 2 else ix
    return int(dx), int(dy), round(float(r.max()), 3)


def motion_note(dx, dy, peak, width=SIZE[0]):
    """Pure. Words for a shift, with UNSURE when the peak is weak."""
    unsure = peak < PEAK_SURE
    parts = []
    if abs(dx) >= MOVE_PX:
        parts.append("picture moves right" if dx > 0 else "picture moves left")
    if abs(dy) >= MOVE_PX:
        parts.append("picture moves down" if dy > 0 else "picture moves up")
    text = " and ".join(parts) if parts else "no whole-picture shift"
    text += f" ({dx / width * 100:+.1f}% of width, {dy / width * 100:+.1f}% of width per {GAP} s)"
    return text + (" UNSURE: weak match, zoom or object motion may be the cause" if unsure else "")


def parse_tsv(tsv, min_conf=OCR_MIN_CONF):
    """Pure. tesseract TSV -> lines [{text, conf, box, unsure}] built from words at confidence >= min_conf."""
    lines = {}
    for row in tsv.splitlines()[1:]:
        cells = row.split("\t")
        if len(cells) < 12 or not cells[11].strip():
            continue
        try:
            conf = float(cells[10])
            x, y, w, h = (int(cells[i]) for i in (6, 7, 8, 9))
        except ValueError:
            continue
        if conf < min_conf:
            continue
        lines.setdefault(tuple(cells[2:5]), []).append((cells[11].strip(), conf, x, y, w, h))
    out = []
    for words in lines.values():
        x0, y0 = min(w[2] for w in words), min(w[3] for w in words)
        x1, y1 = max(w[2] + w[4] for w in words), max(w[3] + w[5] for w in words)
        conf = sum(w[1] for w in words) / len(words)
        out.append({"text": " ".join(w[0] for w in words), "conf": round(conf, 1), "box": [x0, y0, x1 - x0, y1 - y0], "unsure": conf < OCR_SURE})
    return sorted(out, key=lambda l: (l["box"][1], l["box"][0]))


def frame_rgb(video, t, size=SIZE):
    w, h = size
    done = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1", "-vf", f"scale={w}:{h}",
                           "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], capture_output=True)
    if len(done.stdout) != w * h * 3:
        return None
    return np.frombuffer(done.stdout, np.uint8).reshape(h, w, 3)


def ocr_frame(video, t, lang="eng"):
    if not shutil.which("tesseract"):
        return None
    with tempfile.TemporaryDirectory() as tmp:
        png = Path(tmp) / "f.png"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1", str(png)])
        if not png.exists():
            return None
        done = subprocess.run(["tesseract", str(png), "stdout", "-l", lang, "--psm", "11", "tsv"], capture_output=True, text=True)
        return parse_tsv(done.stdout) if done.returncode == 0 else None


def sense(video, t, duration, lang="eng"):
    res = {"t": round(t, 2)}
    a = frame_rgb(video, t)
    if a is None:
        res["error"] = "frame could not be read"
        return res
    res["palette"] = {"source": "numpy 4-level bins", "colours": palette(a)}
    res["luma"] = {"source": "numpy", **luma(a)}
    if t + GAP <= duration:
        b = frame_rgb(video, t + GAP)
        if b is not None:
            gray = lambda x: x.astype(np.float64) @ np.array([0.299, 0.587, 0.114])
            dx, dy, peak = global_shift(gray(a), gray(b))
            res["motion"] = {"source": "numpy phase correlation", "dx": dx, "dy": dy, "peak": peak, "note": motion_note(dx, dy, peak)}
    text = ocr_frame(video, t, lang)
    res["text"] = {"source": "tesseract", "lang": lang, "lines": text} if text is not None else {"source": "tesseract", "lines": None, "note": "tesseract not installed or failed"}
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("outdir")
    ap.add_argument("--picks")
    ap.add_argument("--times")
    ap.add_argument("--lang", default="eng")
    args = ap.parse_args()
    sys.path.insert(0, str(Path(__file__).parent))
    import analyze_media as A
    info = A.ffprobe(args.video)
    if not info["video"]:
        sys.exit("no picture in this file")
    duration = info["duration"]
    if args.times:
        times = [float(x) for x in args.times.split(",")]
    elif args.picks:
        times = [p["t"] for p in json.loads(Path(args.picks).read_text(encoding="utf-8"))["picks"]]
    else:
        times = [duration * (i + 0.5) / 8 for i in range(8)]
    out = [sense(args.video, t, duration, args.lang) for t in times]
    Path(args.outdir).mkdir(parents=True, exist_ok=True)
    Path(args.outdir, "sensors.json").write_text(json.dumps({"duration": duration, "results": out}, indent=1, ensure_ascii=False), encoding="utf-8")
    for r in out:
        if "error" in r:
            print(f"{r['t']:7.2f} s  {r['error']}")
            continue
        cols = " ".join(f"{c['hex']}:{c['share']:.0%}" for c in r["palette"]["colours"])
        mo = r.get("motion", {}).get("note", "motion not measured")
        lines = (r["text"].get("lines") or [])
        txt = "; ".join(l["text"] + (" UNSURE" if l["unsure"] else "") for l in lines[:4]) or ("no text read" if r["text"].get("lines") is not None else "text not read (no tesseract)")
        print(f"{r['t']:7.2f} s  colours {cols} | {r['luma']['note']} | {mo} | text: {txt}")


if __name__ == "__main__":
    main()
