#!/usr/bin/env python3
"""Tests of the CapCut-like powers (project capcut-upgrade). Runs INSIDE the render image, repo at /w:
  docker run --rm -v "$PWD":/w -v "$CLAUDE_OUT":/out IMAGE bash -c 'pip install -q "rembg[cpu]"; python /w/scripts/test_capcut.py /out'
All media is made here (rmbg uses the OpenCV sample photo). Writes capcut_sheet.jpg into the argument folder.
"""
import json
import re
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
W = Path(tempfile.mkdtemp())
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else W)
SZ = (360, 640)
RESULTS, SHOTS = [], []


def sh(*cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError((r.stderr or r.stdout).strip()[-500:])
    return r.stdout


def ff(*args):
    sh("ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args)


def dur(path):
    return float(sh("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path))


def frame(path, t):
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(path), "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"]
    data = subprocess.run(cmd, capture_output=True).stdout
    import io
    return np.asarray(Image.open(io.BytesIO(data)).convert("RGB")).astype(float)


def audio(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def rms(path, a, b):
    x = audio(path)[int(a * 48000):int(b * 48000)]
    return float(np.sqrt(np.mean(x ** 2))) if len(x) else 0.0


def at(img, x, y):
    h, w = img.shape[:2]
    px, py = int(x * (w - 1)), int(y * (h - 1))
    return img[max(py - 3, 0):py + 4, max(px - 3, 0):px + 4].reshape(-1, 3).mean(axis=0)


NAMES = {"red": (255, 0, 0), "green": (0, 255, 0), "blue": (0, 0, 255), "white": (255, 255, 255), "black": (0, 0, 0),
         "yellow": (255, 255, 0), "cyan": (0, 255, 255)}


def color(img, x, y):
    v = at(img, x, y)
    return min(NAMES, key=lambda n: np.abs(v - NAMES[n]).sum())


def quads(img):
    return [color(img, x, y) for x, y in ((0.25, 0.25), (0.75, 0.25), (0.25, 0.75), (0.75, 0.75))]


def edit(name, clips, media, **extra):
    plan = {"v": 1, "size": list(SZ), "fps": 30, "media": media, "clips": clips, **extra}
    f = W / f"{name}.json"
    f.write_text(json.dumps(plan), encoding="utf-8")
    out = W / f"{name}.mp4"
    log = sh(sys.executable, HERE / "edit_run.py", f, W, out)
    if "MISMATCH" in log:
        raise RuntimeError(log.strip()[-300:])
    return out


def shot(label, img):
    im = Image.fromarray(img.astype(np.uint8)).resize((135, 240))
    ImageDraw.Draw(im).rectangle([0, 0, 135, 13], fill=(0, 0, 0))
    ImageDraw.Draw(im).text((2, 1), label, fill=(255, 255, 255))
    SHOTS.append(im)


def test(name):
    def wrap(fn):
        try:
            note = fn() or ""
            RESULTS.append((True, name, note))
        except Exception as error:
            line = traceback.extract_tb(error.__traceback__)[-1].line
            RESULTS.append((False, name, f"{type(error).__name__}: {str(error)[-300:]} [{line}]"))
        print(("PASS " if RESULTS[-1][0] else "FAIL ") + name + " " + RESULTS[-1][2], flush=True)
        return fn
    return wrap


def media():
    q = Image.new("RGB", SZ)
    d = ImageDraw.Draw(q)
    for i, c in enumerate(((255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 255))):
        x, y = (i % 2) * 180, (i // 2) * 320
        d.rectangle([x, y, x + 179, y + 319], fill=c)
    q.save(W / "quad.png")
    enc = ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "14"]
    tone = ["-f", "lavfi", "-i", "sine=f=440:r=48000:d=4"]
    ff("-loop", "1", "-framerate", "30", "-t", "4", "-i", W / "quad.png", *tone, *enc, "-shortest", W / "quad.mp4")
    ff("-f", "lavfi", "-i", "color=black:s=360x640:r=30:d=4,format=yuv420p,geq=lum='16+T*50':cb=128:cr=128", *tone, *enc, "-shortest", W / "count.mp4")
    for n, c in (("black", "black"), ("gray", "0x808080"), ("yellow", "yellow")):
        ff("-f", "lavfi", "-i", f"color={c}:s=360x640:r=30:d=4", *tone, *enc, "-shortest", W / f"{n}.mp4")
    Image.new("RGB", (360, 360), (255, 255, 0)).save(W / "square.png")
    g = Image.new("RGB", SZ, (0, 255, 0))
    ImageDraw.Draw(g).rectangle([120, 260, 240, 380], fill=(255, 0, 0))
    g.save(W / "green.png")
    ff("-f", "lavfi", "-i", "testsrc2=s=640x360:r=30:d=2", *enc, W / "wide.mp4")
    cube = ["LUT_3D_SIZE 2"] + [f"{1 - r} {1 - g_} {1 - b}" for b in (0, 1) for g_ in (0, 1) for r in (0, 1)]
    (W / "invert.cube").write_text("\n".join(cube) + "\n")
    ff("-f", "lavfi", "-i", "testsrc2=s=420x700:r=30:d=1", "-frames:v", "1", W / "tex.png")
    ff("-loop", "1", "-framerate", "30", "-t", "3", "-i", W / "tex.png", "-vf",
       "crop=360:640:x='30+14*sin(n*2.3)':y='30+14*cos(n*1.7)'", *enc, W / "shaky.mp4")
    ff("-f", "lavfi", "-i", "color=0x808080:s=360x640:r=30:d=4,noise=alls=12:allf=t", "-f", "lavfi", "-i",
       "sine=f=440:r=48000:d=4,volume='if(lt(t,2),1,0)':eval=frame[s];anoisesrc=r=48000:d=4:a=0.03[n];[s][n]amix=inputs=2:normalize=0",
       *enc, "-c:a", "pcm_s16le", "-shortest", W / "noisy.mov")
    ff("-f", "lavfi", "-i", "testsrc2=s=360x640:r=30:d=4", "-f", "lavfi", "-i",
       "sine=f=440:r=48000:d=4,volume='if(between(t,1,3),0,1)':eval=frame", *enc, "-shortest", W / "gap.mp4")
    ff("-f", "lavfi", "-i", "aevalsrc='if(lt(mod(t,0.5),0.03),sin(2*PI*1000*t),0)':s=44100:d=8", W / "clicks.wav")
    ff("-f", "lavfi", "-i", "sine=f=880:r=48000:d=0.5", W / "beep.wav")


media()
Q = {"a": "quad.mp4"}
BASE = ["red", "green", "blue", "white"]


def one(name, media_=None, t=1.0, **clip):
    out = edit(name, [{"src": "a", "in": 0, "out": 2, **clip}], media_ or Q)
    img = frame(out, t)
    shot(name, img)
    return out, img


@test("short silent edit")
def _():
    for d in (0.5, 2, 2.9):
        out = edit(f"silent{int(d * 10)}", [{"src": "a", "in": 0, "out": d, "mute": True}], Q)
        assert abs(dur(out) - d) < 0.2 and rms(out, 0, d) < 0.001, (d, dur(out), rms(out, 0, d))


@test("rotate flip crop")
def _():
    want = {"rot90": ({"rotate": 90}, ["blue", "red", "white", "green"]), "rot180": ({"rotate": 180}, ["white", "blue", "green", "red"]),
            "rot270": ({"rotate": 270}, ["green", "white", "red", "blue"]), "fliph": ({"flip": "h"}, ["green", "red", "white", "blue"]),
            "flipv": ({"flip": "v"}, ["blue", "white", "red", "green"]), "fliphv": ({"flip": "hv"}, ["white", "blue", "green", "red"]),
            "crop": ({"crop": [0, 0, 0.5, 0.5]}, ["red"] * 4)}
    for name, (clip, expect) in want.items():
        got = quads(one(name, **clip)[1])
        assert got == expect, f"{name}: {got} != {expect}"


@test("reverse")
def _():
    out = edit("reverse", [{"src": "a", "in": 0, "out": 4, "reverse": True}], {"a": "count.mp4"})
    a, b = frame(out, 0.5).mean(), frame(out, 3.5).mean()
    assert a > 180 and b < 45, (a, b)
    return f"brightness {a:.0f} -> {b:.0f}"


@test("freeze")
def _():
    out = edit("freeze", [{"src": "a", "in": 0, "out": 4, "freeze": {"at": 1.0, "dur": 1.0}}], {"a": "count.mp4"})
    v = [frame(out, t).mean() for t in (1.2, 1.8, 3.0)]
    assert abs(dur(out) - 5) < 0.2 and abs(v[0] - v[1]) < 3 and abs(v[0] - 58) < 10 and abs(v[2] - 116) < 10, (dur(out), v)
    assert rms(out, 1.2, 1.8) < 0.1 * rms(out, 0.2, 0.8), "sound not silent in the freeze"
    return f"{dur(out):.2f}s held {v[0]:.0f}/{v[1]:.0f}"


@test("speed ramp + transition after freeze")
def _():
    out = edit("ramp", [{"src": "a", "in": 0, "out": 4, "ramp": [1, 3]}], {"a": "count.mp4"})
    d = dur(out)
    early = frame(out, 0.6).mean() - frame(out, 0.2).mean()
    late = frame(out, d - 0.2).mean() - frame(out, d - 0.6).mean()
    assert abs(d - 2.2) < 0.2 and late > early * 1.6 and rms(out, 0.5, 1.5) > 0.01, (d, early, late)
    both = edit("ramp_fade", [{"src": "a", "in": 0, "out": 2, "freeze": {"at": 1, "dur": 0.5}},
                              {"src": "a", "in": 0, "out": 4, "ramp": [2, 1, 2], "trans": {"type": "fade", "dur": 0.4}}], {"a": "count.mp4"})
    return f"{d:.2f}s step early {early:.0f} late {late:.0f}; joined {dur(both):.2f}s"


@test("fit blur")
def _():
    w = {"a": "wide.mp4"}
    plain = one("contain", w, fit="contain")[1]
    blur = one("fitblur", w, fit="blur")[1]
    assert plain[:80].mean() < 10 and blur[:80].mean() > 40, (plain[:80].mean(), blur[:80].mean())


@test("filters and lut")
def _():
    w = {"a": "wide.mp4", "l": "invert.cube"}
    plain = one("plain", w)[1]
    notes = []
    for name in ("warm", "cool", "bw", "vintage", "cinema", "vivid", "fade", "sharp", "blur", "vignette"):
        img = one("f_" + name, w, filter=name)[1]
        diff = np.abs(img - plain).mean()
        notes.append(f"{name}={diff:.1f}")
        assert diff > 0.7, f"{name} changes almost nothing ({diff:.2f})"
        if name == "bw":
            assert np.abs(img[..., 0] - img[..., 2]).mean() < 4, "bw still has colour"
    got = quads(one("lut", {"a": "quad.mp4", "l": "invert.cube"}, lut="l")[1])
    assert got[0] == "cyan" and got[3] == "black", got
    return " ".join(notes)


@test("stabilize")
def _():
    s = {"a": "shaky.mp4"}
    def motion(p):
        return float(np.mean([np.abs(frame(p, t + 1 / 30) - frame(p, t)).mean() for t in (0.5, 0.9, 1.1, 1.3, 1.5)]))
    a, b = motion(one("unstab", s)[0]), motion(one("stab", s, stabilize=True)[0])
    assert b < a * 0.8, (a, b)
    return f"frame change {a:.1f} -> {b:.1f}"


@test("denoise picture and sound")
def _():
    n = {"a": "noisy.mov"}
    a = edit("noisy", [{"src": "a", "in": 0, "out": 4}], n)
    b = edit("denoised", [{"src": "a", "in": 0, "out": 4, "denoise": True}], n)
    pa, pb = frame(a, 1).std(), frame(b, 1).std()
    na, nb = rms(a, 2.5, 3.5) / rms(a, 0.5, 1.5), rms(b, 2.5, 3.5) / rms(b, 0.5, 1.5)
    assert pb < pa * 0.8 and nb < na * 0.7, (pa, pb, na, nb)
    return f"picture noise {pa:.1f} -> {pb:.1f}, sound noise/tone {na:.3f} -> {nb:.3f}"


def layered(name, layer, base="black.mp4", t=1.0, **extra):
    out = edit(name, [{"src": "a", "in": 0, "out": 4, "mute": True}],
               {"a": base, "y": "yellow.mp4", "s": "square.png", "g": "green.png", "gr": "gray.mp4", "b": "beep.wav"},
               layers=[layer] if layer else [], **extra)
    img = frame(out, t)
    shot(name, img)
    return out, img


@test("split screen box")
def _():
    img = layered("box", {"src": "y", "box": [0, 0.5, 1, 0.5]}, "quad.mp4")[1]
    assert quads(img) == ["red", "green", "yellow", "yellow"], quads(img)


@test("chroma key")
def _():
    img = layered("chroma", {"src": "g", "chroma": {"color": "#00ff00"}}, "quad.mp4")[1]
    assert color(img, 0.5, 0.5) == "red" and color(img, 0.25, 0.25) == "red" and color(img, 0.75, 0.75) == "white", quads(img)
    assert color(img, 0.25, 0.75) == "blue", quads(img)


@test("mask circle and rounded")
def _():
    # 288 px square in the middle: x 36..324, y 176..464
    corner, edge = (44 / 359, 184 / 639), (44 / 359, 0.5)
    a = layered("circle", {"src": "s", "scale": 0.8, "mask": "circle"})[1]
    b = layered("rounded", {"src": "s", "scale": 0.8, "mask": "rounded"})[1]
    assert color(a, 0.5, 0.5) == "yellow" and color(a, *corner) == "black", "circle"
    assert color(b, *edge) == "yellow" and color(b, *corner) == "black", "rounded"


@test("blend and opacity")
def _():
    img = layered("multiply", {"src": "gr", "blend": "multiply"}, "quad.mp4")[1]
    v = at(img, 0.25, 0.25)
    assert 100 < v[0] < 160 and v[1] < 25 and v[2] < 25, v
    half = at(layered("opacity", {"src": "y", "box": [0, 0, 1, 1], "opacity": 0.5})[1], 0.5, 0.5)
    assert 100 < half[0] < 160 and half[2] < 25, half


@test("keyframes x, opacity, scale")
def _():
    base = {"src": "s", "scale": 0.2}
    out, img = layered("key_x", {**base, "keys": [{"t": 0, "x": 0.25}, {"t": 2, "x": 0.75}]}, t=0.05)
    late = frame(out, 2.5)
    assert color(img, 0.25, 0.5) == "yellow" and color(img, 0.75, 0.5) == "black", "start position"
    assert color(late, 0.75, 0.5) == "yellow" and color(late, 0.25, 0.5) == "black", "end position"
    out = layered("key_op", {**base, "keys": [{"t": 0, "opacity": 0}, {"t": 2, "opacity": 1}]})[0]
    v = [at(frame(out, t), 0.5, 0.5)[0] for t in (0.1, 1.0, 2.5)]
    assert v[0] < 30 and 90 < v[1] < 170 and v[2] > 220, v
    out = layered("key_scale", {**base, "keys": [{"t": 0, "scale": 0.2}, {"t": 2, "scale": 0.8}]})[0]
    area = [float((frame(out, t)[..., 0] > 128).mean()) for t in (0.1, 1.0, 2.5)]
    assert area[0] < area[1] < area[2] and area[2] > area[0] * 8, area


@test("layer timing, layer sound, sfx")
def _():
    out, img = layered("layer_snd", {"src": "y", "at": 1, "dur": 1, "scale": 0.5, "vol": 1}, t=0.5)
    assert color(img, 0.5, 0.5) == "black" and color(frame(out, 1.5), 0.5, 0.5) == "yellow" and color(frame(out, 2.5), 0.5, 0.5) == "black"
    a, b = rms(out, 0.2, 0.8), rms(out, 1.2, 1.8)
    assert b > 0.02 and a < b * 0.1, (a, b)
    out = layered("sfx", None, sfx=[{"src": "b", "at": 2.0}])[0]
    a, b = rms(out, 1.0, 1.8), rms(out, 2.05, 2.45)
    assert b > 0.02 and a < b * 0.1, (a, b)


@test("text styles")
def _():
    plain = layered("nostyle", None)[1]
    notes = []
    for name in ("box", "clean", "outline", "yellow", "title"):
        img = layered("t_" + name, None, "gray.mp4", texts=[{"at": 0, "dur": 3, "text": "Hello", "style": name}])[1]
        changed = int((np.abs(img - 128).sum(axis=2) > 60).sum())
        notes.append(f"{name}={changed}")
        assert changed > 200, f"{name}: no text seen"
        if name == "yellow":
            assert int(((img[..., 0] > 200) & (img[..., 1] > 180) & (img[..., 2] < 90)).sum()) > 100, "not yellow"
    assert plain.mean() < 10
    return " ".join(notes)


@test("autocut")
def _():
    out = W / "autocut.mp4"
    log = sh(sys.executable, HERE / "edit_auto.py", "autocut", W / "gap.mp4", out, "--size", "360x640")
    assert abs(dur(out) - 2.2) < 0.25, (dur(out), log)
    return log.strip().splitlines()[-1]


@test("beatsync")
def _():
    out = W / "beat.mp4"
    log = sh(sys.executable, HERE / "edit_auto.py", "beatsync", W / "clicks.wav", out, W / "quad.png", W / "yellow.mp4",
             "--every", "2", "--dur", "6", "--size", "360x640")
    line = log.strip().splitlines()[-1]
    bpm = int(re.search(r"at (\d+) BPM", line).group(1))
    cuts = [float(x) for x in line.split("BPM:")[1].split()]
    off = [min(c % 0.5, 0.5 - c % 0.5) for c in cuts]
    assert abs(bpm - 120) <= 3 and len(cuts) >= 4 and max(off) < 0.09 and abs(dur(out) - 6) < 0.3, (line, dur(out))
    a, b = frame(out, cuts[0] - 0.2), frame(out, cuts[0] + 0.2)
    assert np.abs(a - b).mean() > 40, "picture does not change at the cut"
    shot("beat", b)
    return line


@test("rmbg")
def _():
    sh("curl", "-fsSL", "-o", W / "photo.jpg", "https://raw.githubusercontent.com/opencv/opencv/4.x/samples/data/messi5.jpg")
    ff("-loop", "1", "-framerate", "30", "-t", "1", "-i", W / "photo.jpg", "-c:v", "libx264", "-pix_fmt", "yuv420p", W / "person.mp4")
    log = sh(sys.executable, HERE / "edit_auto.py", "rmbg", W / "person.mp4", W / "cut.webm")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-c:v", "libvpx-vp9", "-i", str(W / "cut.webm"), "-frames:v", "1", "-f", "rawvideo",
                          "-pix_fmt", "rgba", "-"], capture_output=True).stdout
    alpha = np.frombuffer(raw, dtype=np.uint8).reshape(342, 548, 4)[..., 3].astype(float) / 255
    assert alpha[:20, :20].mean() < 0.1 and 0.05 < alpha.mean() < 0.7, (alpha[:20, :20].mean(), alpha.mean())
    out = edit("rmbg_layer", [{"src": "a", "in": 0, "out": 1, "mute": True}], {"a": "quad.mp4", "c": "cut.webm"},
               layers=[{"src": "c", "scale": 1.0}])
    img = frame(out, 0.5)
    shot("rmbg", img)
    assert color(img, 0.02, 0.32) == "red", "base not visible around the cutout"
    return f"{log.strip().splitlines()[-1].split(': ', 1)[-1]}, subject {alpha.mean():.0%} of the frame"


cols = 8
sheet = Image.new("RGB", (135 * cols, 240 * ((len(SHOTS) + cols - 1) // cols)), (40, 40, 40))
for i, im in enumerate(SHOTS):
    sheet.paste(im, ((i % cols) * 135, (i // cols) * 240))
sheet.save(OUT / "capcut_sheet.jpg", quality=72)
failed = [n for ok, n, _note in RESULTS if not ok]
print(f"TOTAL {len(RESULTS) - len(failed)}/{len(RESULTS)} passed" + (f"; FAILED: {', '.join(failed)}" if failed else ""))
sys.exit(1 if failed else 0)
