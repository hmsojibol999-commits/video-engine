#!/usr/bin/env python3
"""Edit executor v1 (project video-editor-engine, tasks 5-6). Runs in the render image (ffmpeg, fontconfig).

Usage: edit_run.py PLAN.json MEDIADIR OUT.mp4 [--preview] [--dry] [--words TRANSCRIPT.json --words-src KEY --words-out WORDS.json [--words-only]]
  --moments OUT.json  write the middle of every fx and transition (output seconds); --src-moments IN.json {file name: [seconds]} adds those of source clips
  --preview  half size, fast encode (for checking), --dry  only write and print the ffmpeg filter script.
  --words    map the words of a transcript.json (media_transcribe.py) from SOURCE seconds of media key KEY to OUTPUT seconds of this plan
             (trims, speed, joins) and write [{"text","start","end"}] to --words-out: ready as the word list of FX.kinetic.
             A word is kept when its middle lies inside a clip's in..out. --words-only stops after that (no render; OUT is not written).
             Map with the plan WITHOUT overlays (the overlay is made from the mapped words, then added to the plan).

PLAN (v1):
{"v":1, "size":[1080,1920], "fps":30,
 "media":{"a":"clip1.mp4", "p":"photo.jpg", "m":"song.mp3"},           key -> file name inside MEDIADIR
 "clips":[
   {"src":"a", "in":2.0, "out":8.5, "speed":1.0, "zoom":[1.0,1.15], "focus":[0.5,0.4],
    "fit":"cover|contain", "vol":1.0, "mute":false, "trans":{"type":"fade","dur":0.4}},   trans = transition INTO this clip
   {"src":"p", "dur":3.0, "motion":"kenburns"}],                         photos need dur
 "trans":{"type":"fade","dur":0.4},                                    default transition for every join (optional)
 "grade":{"brightness":0.0, "contrast":1.0, "saturation":1.0, "gamma":1.0},
 "texts":[{"at":1.0, "dur":2.0, "text":"Hello", "pos":"bottom|center|top", "size":64, "color":"#ffffff", "bg":"#00000099"}],
 "subs":{"pos":"bottom", "lines":[{"src":"a", "s":1.2, "e":3.0, "text":"..."}]},     lines in SOURCE seconds (made by subs_from_transcript.py)
 "fx":[{"type":"punch|shake|glitch", "at":1.0, "dur":0.5, "power":0.12}],   effects on the VIDEO (output seconds); power: punch 0.01-0.5 zoom, shake 1-80 px, glitch 1-40 px
 "music":{"src":"m", "vol":0.2, "duck":true},
MORE (edit_fx.py): clip reverse, freeze{at,dur}, rotate, flip, crop, fit "blur", filter, lut, denoise, stabilize, ramp [speeds];
 layers[] (PiP, split screen, chroma, mask, blend, keys), sfx[], texts/subs "style".
 "overlays":[{"src":"o", "at":0.5}]}                                  o = alpha .webm from overlay_render.py, drawn over the whole edit from second `at`
Times: in/out are seconds of the SOURCE, at/dur are seconds of the OUTPUT. A bad plan stops with 'plan error: ...'.
"""
import argparse
import html as htmllib
import json
import re
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

import edit_fx as cfx

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
XFADE_TYPES = {"fade", "dissolve", "wipeleft", "wiperight", "slideleft", "slideright", "circleopen",
               "circleclose", "fadeblack", "pixelize", "radial", "smoothleft", "smoothright"}


die_prefix = "plan error: "


def die(message):
    sys.exit(die_prefix + message)


def num(value, name, lo, hi, default=None):
    if value is None:
        if default is None:
            die(f"{name} is required")
        return float(default)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not lo <= value <= hi:
        die(f"{name} must be a number from {lo} to {hi}, got {value!r}")
    return float(value)


def probe(path):
    if path.suffix.lower() == ".cube":
        if not path.is_file():
            die(f"cannot read {path.name}")
        return {"path": path, "duration": 0.0, "video": False, "audio": False, "image": False}
    r = subprocess.run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)],
                       capture_output=True, text=True)
    if r.returncode:
        die(f"cannot read {path.name}: {r.stderr.strip()[:150]}")
    data = json.loads(r.stdout)
    kinds = {s["codec_type"] for s in data["streams"]}
    return {"path": path, "duration": float(data["format"].get("duration") or 0), "video": "video" in kinds,
            "audio": "audio" in kinds, "image": path.suffix.lower() in IMAGE_EXT}


def atempo(speed):
    parts = []
    while speed > 2.0:
        parts.append("atempo=2.0")
        speed /= 2.0
    while speed < 0.5:
        parts.append("atempo=0.5")
        speed *= 2.0
    parts.append(f"atempo={speed:.5f}")
    return ",".join(parts)


def font_for(text):
    bengali = any("\u0980" <= ch <= "\u09ff" for ch in text)
    if bengali and any(ch.isascii() and ch.isalpha() for ch in text):
        # Noto Sans Bengali has no Latin glyphs (English words drew as boxes): mixed lines use FreeSans (has both)
        r = subprocess.run(["fc-match", "-f", "%{family}|%{file}", "FreeSans:style=Regular"], capture_output=True, text=True)
        fam, _, path = r.stdout.partition("|")
        if "FreeSans" in fam and path.strip():
            return path.strip()
    pattern = ("Noto Sans Bengali" if bengali else "Noto Sans") + ":bold"
    r = subprocess.run(["fc-match", "-f", "%{file}", pattern], capture_output=True, text=True)
    if not r.stdout.strip():
        die(f"no font found for {pattern}")
    return r.stdout.strip()


def wrap_text(text, fsize, width):
    """drawtext cannot wrap: break lines by an estimate (about 0.6 x font size per character)."""
    limit = max(int(width * 0.88 / (fsize * 0.6)), 8)
    lines = []
    for para in text.split("\n"):
        lines += textwrap.wrap(para, width=limit) or [""]
    return "\n".join(lines)


def is_mixed(text):
    """Bangla letters AND English letters in one text: drawtext cannot switch fonts inside a line."""
    return any("\u0980" <= ch <= "\u09ff" for ch in text) and any(ch.isascii() and ch.isalpha() for ch in text)


def css_color(value, name):
    v = str(value).strip()
    if re.fullmatch(r"#[0-9a-fA-F]{8}", v):
        r, g, b, a = (int(v[i:i + 2], 16) for i in (1, 3, 5, 7))
        return f"rgba({r},{g},{b},{a / 255:.3f})"
    if re.fullmatch(r"#[0-9a-fA-F]{3,6}|[A-Za-z]{3,20}", v):
        return v
    die(f"{name}: color must look like #ffffff, #00000099 or a plain color name")


def caption_pngs(jobs, W, H, tmp):
    """Mixed Bangla+English lines: Chromium draws them (real shaping, a font per script) into transparent PNGs.
    Returns {k: path}; {} when Chromium is missing or fails (then drawtext + FreeSans is used)."""
    if not jobs:
        return {}
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return {}
    out = {}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--proxy-server=http://127.0.0.1:9"])
            page = browser.new_page(viewport={"width": W, "height": H})
            for j in jobs:
                body = (f"<body style='margin:0;background:transparent'><div id=c style=\"display:inline-block;box-sizing:border-box;"
                        f"max-width:{int(W * 0.92)}px;padding:{j['pad']}px;background:{j['bg']};color:{j['color']};"
                        f"font:700 {j['size']}px/1.3 'Noto Sans Bengali','Noto Sans',sans-serif;text-align:center;"
                        f"white-space:pre-wrap;overflow-wrap:anywhere\">{htmllib.escape(j['text'])}</div></body>")
                page.set_content(body)
                path = Path(tmp) / f"cap{j['k']}.png"
                page.locator("#c").screenshot(path=str(path), omit_background=True)
                out[j["k"]] = path
            browser.close()
    except Exception as error:  # fall back to drawtext + FreeSans
        print(f"note: Chromium captions failed ({str(error)[:120]}); using drawtext + FreeSans")
        return {}
    return out


def build(plan, mediadir, preview, tmp, maps=None):
    if plan.get("v") != 1:
        die("v must be 1")
    size = plan.get("size", [1080, 1920])
    if not (isinstance(size, list) and len(size) == 2 and all(isinstance(x, int) and 64 <= x <= 4096 and x % 2 == 0 for x in size)):
        die("size must be [width, height], even whole numbers 64..4096")
    W, H = size
    fps = int(num(plan.get("fps"), "fps", 10, 60, 30))
    media = plan.get("media")
    if not isinstance(media, dict) or not media:
        die("media must map a key to a file name")
    files = {key: probe(Path(mediadir) / Path(name).name) for key, name in media.items()}
    clips = plan.get("clips")
    if not isinstance(clips, list) or not clips:
        die("clips must be a non-empty list")

    inputs, chains, ds, clip_map = [], [], [], []
    for i, c in enumerate(clips):
        label = f"clip {i + 1}"
        if c.get("src") not in files:
            die(f"{label}: src {c.get('src')!r} is not in media")
        info = files[c["src"]]
        speed = num(c.get("speed"), f"{label} speed", 0.25, 4, 1.0)
        if info["image"]:
            d = num(c.get("dur"), f"{label} dur (photos need dur)", 0.2, 600)
            inputs += ["-loop", "1", "-framerate", str(fps), "-t", f"{d:.3f}", "-i", str(info["path"])]
            speed = 1.0
        elif info["video"]:
            t_in = num(c.get("in"), f"{label} in", 0, 86400, 0)
            t_out = num(c.get("out"), f"{label} out", 0, 86400, info["duration"])
            if t_out > info["duration"] + 0.05:
                die(f"{label}: out {t_out} is after the end of the file ({info['duration']:.2f}s)")
            if t_out <= t_in:
                die(f"{label}: out must be after in")
            inputs += ["-ss", f"{t_in:.3f}", "-t", f"{t_out - t_in:.3f}", "-i", str(info["path"])]
            d = (t_out - t_in) / speed
        else:
            die(f"{label}: {c['src']} has no picture")
        moving = info["video"] and not info["image"]
        v_time, a_time = f"setpts=(PTS-STARTPTS)/{speed:.5f}", atempo(speed) if speed != 1.0 else "anull"
        pre = cfx.pre_filters(c, label, die, num)
        if c.get("reverse"):
            if not moving or t_out - t_in > 30:
                die(f"{label}: reverse needs a video part of at most 30 s")
            pre.append("reverse")
        if c.get("ramp"):
            if not moving:
                die(f"{label}: ramp needs a video")
            v_time, a_time, d = cfx.ramp(c, i, t_out - t_in, die, num)
            pre.insert(0, "setpts=PTS-STARTPTS")
        held = cfx.freeze(c, i, d, fps, die, num) if c.get("freeze") else None
        full = d + (held[2] if held else 0)
        ds.append(full)
        linear = moving and not (c.get("reverse") or c.get("ramp") or held)
        if moving and not linear and plan.get("subs"):
            print(f"note: {label} uses reverse/ramp/freeze: its subtitles and words are NOT mapped")
        clip_map.append((c["src"], t_in, t_out, speed) if linear else None)
        z0, z1 = (1.0, 1.15) if (c.get("motion") == "kenburns" and "zoom" not in c) else (1.0, 1.0)
        if "zoom" in c:
            zoom = c["zoom"]
            if not (isinstance(zoom, list) and len(zoom) == 2):
                die(f"{label}: zoom must be [start, end]")
            z0, z1 = num(zoom[0], f"{label} zoom start", 1, 3), num(zoom[1], f"{label} zoom end", 1, 3)
        fx, fy = (c.get("focus") or [0.5, 0.5])
        fx, fy = num(fx, f"{label} focus x", 0, 1), num(fy, f"{label} focus y", 0, 1)
        ss = 2 if info["image"] else 1
        fit = c.get("fit", "cover")
        f = pre + [v_time, f"fps={fps}"]
        if fit == "cover":
            f += [f"scale={W * ss}:{H * ss}:force_original_aspect_ratio=increase", f"crop={W * ss}:{H * ss}"]
        elif fit == "contain":
            f += [f"scale={W * ss}:{H * ss}:force_original_aspect_ratio=decrease",
                  f"pad={W * ss}:{H * ss}:(ow-iw)/2:(oh-ih)/2:color=black"]
        elif fit == "blur":
            f.append(cfx.blur_fit(i, W * ss, H * ss))
        else:
            die(f"{label}: fit must be cover, contain or blur")
        if z0 != 1.0 or z1 != 1.0:
            frames = max(d * fps, 1)
            f.append(f"zoompan=z='{z0}+({z1}-{z0})*min(on/{frames:.1f},1)':x='(iw-iw/zoom)*{fx}':y='(ih-ih/zoom)*{fy}'"
                     f":d=1:s={W * ss}x{H * ss}:fps={fps}")
        if ss == 2:
            f.append(f"scale={W}:{H}:flags=lanczos")
        f += cfx.look_filters(c, label, files, die) + ["setsar=1", "format=yuv420p"] + ([held[0]] if held else [])
        chains.append(f"[{i}:v]" + ",".join(f) + f"[v{i}]")

        if info["audio"] and not info["image"] and not c.get("mute"):
            vol = num(c.get("vol"), f"{label} vol", 0, 4, 1.0)
            clean = ["areverse"] if c.get("reverse") else []
            clean += ["afftdn=nf=-25"] if c.get("denoise") else []
            chain = ["asetpts=PTS-STARTPTS", *clean, a_time, "aresample=48000", "aformat=sample_fmts=fltp:channel_layouts=stereo",
                     f"volume={vol}", f"apad=whole_dur={d:.3f}", f"atrim=end={d:.3f}"] + ([held[1]] if held else [])
            chains.append(f"[{i}:a]" + ",".join(chain) + f"[a{i}]")
        else:
            chains.append(f"anullsrc=r=48000:cl=stereo,atrim=end={full:.3f},asetpts=PTS-STARTPTS[a{i}]")

    n = len(clips)
    default_trans = plan.get("trans")
    if n == 1 or not (default_trans or any(c.get("trans") for c in clips[1:])):
        joined = "".join(f"[v{i}][a{i}]" for i in range(n))
        chains.append(f"{joined}concat=n={n}:v=1:a=1[vcat][acat]")
        total = sum(ds)
        starts = [sum(ds[:i]) for i in range(n)]
    else:
        cur_v, cur_a, length = "v0", "a0", ds[0]
        starts = [0.0]
        for i in range(1, n):
            t = clips[i].get("trans") or default_trans or {"type": "fade", "dur": 0.08}
            kind = t.get("type", "fade")
            if kind not in XFADE_TYPES:
                die(f"clip {i + 1}: transition {kind!r} is not one of {sorted(XFADE_TYPES)}")
            x = num(t.get("dur"), f"clip {i + 1} transition dur", 0.05, 3, 0.4)
            if x >= min(length, ds[i]):
                die(f"clip {i + 1}: transition ({x}s) is not shorter than the clips around it")
            starts.append(length - x)
            chains.append(f"[{cur_v}][v{i}]xfade=transition={kind}:duration={x:.3f}:offset={length - x:.3f}[xv{i}]")
            chains.append(f"[{cur_a}][a{i}]acrossfade=d={x:.3f}:c1=tri:c2=tri[xa{i}]")
            cur_v, cur_a, length = f"xv{i}", f"xa{i}", length + ds[i] - x
        chains.append(f"[{cur_v}]null[vcat]")
        chains.append(f"[{cur_a}]anull[acat]")
        total = length

    vlabel = "vcat"
    grade = plan.get("grade")
    if grade:
        b = num(grade.get("brightness"), "grade brightness", -1, 1, 0)
        c_ = num(grade.get("contrast"), "grade contrast", 0, 3, 1)
        s_ = num(grade.get("saturation"), "grade saturation", 0, 3, 1)
        g_ = num(grade.get("gamma"), "grade gamma", 0.1, 3, 1)
        chains.append(f"[{vlabel}]eq=brightness={b}:contrast={c_}:saturation={s_}:gamma={g_}[vg]")
        vlabel = "vg"

    for k, e in enumerate(plan.get("fx") or []):  # video effects: ffmpeg filters on the joined video (overlay FX cannot move it)
        kind = e.get("type")
        if kind not in ("punch", "shake", "glitch"):
            die(f"fx {k + 1}: type must be punch, shake or glitch")
        a = num(e.get("at"), f"fx {k + 1} at", 0, total, None)
        d = num(e.get("dur"), f"fx {k + 1} dur", 0.05, 10, 0.5)
        b = a + d
        win = f"between(t,{a:.3f},{b:.3f})"
        if kind == "punch":
            power = num(e.get("power"), f"fx {k + 1} power", 0.01, 0.5, 0.12)
            z = f"(1+{power}*{win}*sin(PI*(t-{a:.3f})/{d:.3f}))"
            f = (f"scale=w='trunc(iw*{z}/2)*2':h='trunc(ih*{z}/2)*2':eval=frame,crop={W}:{H}")
        elif kind == "shake":
            power = num(e.get("power"), f"fx {k + 1} power", 1, 80, 18)
            z = f"(1+{2.2 * power / W:.5f}*{win})"
            dec = f"{power}*{win}*(1-(t-{a:.3f})/{d:.3f})"
            f = (f"scale=w='trunc(iw*{z}/2)*2':h='trunc(ih*{z}/2)*2':eval=frame,"
                 f"crop={W}:{H}:x='(iw-{W})/2+{dec}*sin(t*70)':y='(ih-{H})/2+{dec}*cos(t*90)'")
        else:
            power = int(num(e.get("power"), f"fx {k + 1} power", 1, 40, 12))
            f = f"rgbashift=rh=-{power}:bh={power}:enable='{win}',noise=alls=25:allf=t:enable='{win}'"
        chains.append(f"[{vlabel}]{f}[vfx{k}]")
        vlabel = f"vfx{k}"

    vlabel, extra_audio, layer_moments = cfx.layers(plan, files, inputs, chains, vlabel, W, H, fps, total, die, num)

    items = list(plan.get("texts") or [])
    subs = plan.get("subs") or {}
    for line in subs.get("lines") or []:  # subtitle times are SOURCE seconds; map them through the cuts
        for cm, st in zip(clip_map, starts):
            if cm is None or cm[0] != line.get("src"):
                continue
            a, b = max(float(line["s"]), cm[1]), min(float(line["e"]), cm[2])
            if b - a < 0.05:
                continue
            items.append({"at": min(st + (a - cm[1]) / cm[3], total), "dur": (b - a) / cm[3], "text": line["text"],
                          "pos": subs.get("pos"), "size": subs.get("size"), "color": subs.get("color"),
                          "bg": subs.get("bg"), "style": subs.get("style")})
    items = [cfx.text_style(t, die) for t in items]
    jobs = []
    for k, t in enumerate(items):  # mixed Bangla+English lines become Chromium PNGs, all in one browser start
        text = str(t.get("text", ""))
        if text and is_mixed(text):
            fsize = int(num(t.get("size"), f"text {k + 1} size", 12, 400, round(H * 0.04)))
            jobs.append({"k": k, "text": text, "size": fsize, "pad": fsize // 3,
                         "color": css_color(t.get("color", "#ffffff"), f"text {k + 1} color"),
                         "bg": css_color(t.get("bg", "#00000099"), f"text {k + 1} bg")})
    cap_png = caption_pngs(jobs, W, H, tmp)
    for k, t in enumerate(items):
        text = str(t.get("text", ""))
        if not text:
            die(f"text {k + 1}: text is empty")
        at = num(t.get("at"), f"text {k + 1} at", 0, total, None)
        dur = num(t.get("dur"), f"text {k + 1} dur", 0.02, 600, None)
        fsize = int(num(t.get("size"), f"text {k + 1} size", 12, 400, round(H * 0.04)))
        pos = t.get("pos", "bottom")
        y = {"bottom": f"h*0.78", "center": "(h-text_h)/2", "top": "h*0.12"}.get(pos)
        if y is None:
            die(f"text {k + 1}: pos must be bottom, center or top")
        if k in cap_png:  # PNG from Chromium, shown from `at` for `dur`
            ci = inputs.count("-i")
            inputs += ["-loop", "1", "-framerate", str(fps), "-t", f"{dur:.3f}", "-i", str(cap_png[k])]
            pad = fsize // 3
            yy = {"bottom": f"H*0.78-{pad}", "center": "(H-h)/2", "top": f"H*0.12-{pad}"}[pos]
            chains.append(f"[{ci}:v]format=rgba,setpts=PTS-STARTPTS+{at:.3f}/TB[cap{k}]")
            chains.append(f"[{vlabel}][cap{k}]overlay=x=(W-w)/2:y={yy}:eof_action=pass:format=auto:"
                          f"enable='between(t,{at:.3f},{at + dur:.3f})'[vt{k}]")
            vlabel = f"vt{k}"
            continue
        text = wrap_text(text, fsize, W)
        txt_file = Path(tmp) / f"text{k}.txt"
        txt_file.write_text(text, encoding="utf-8")
        color, bg = t.get("color", "#ffffff"), t.get("bg", "#00000099")
        border = int(num(t.get("border"), f"text {k + 1} border", 0, 20, 0))
        boxed = 0 if str(bg).lower() == "#00000000" else 1
        chains.append(f"[{vlabel}]drawtext=fontfile='{font_for(text)}':textfile='{txt_file}':fontsize={fsize}:fontcolor={color}:"
                      f"x=(w-text_w)/2:y={y}:text_align=center:box={boxed}:boxcolor={bg}:boxborderw={fsize // 3}:borderw={border}:bordercolor=black:"
                      f"enable='between(t,{at:.3f},{at + dur:.3f})'[vt{k}]")
        vlabel = f"vt{k}"

    alabel = "acat"
    music = plan.get("music")
    if music:
        if music.get("src") not in files or not files[music["src"]]["audio"]:
            die("music.src must be a media key of an audio file")
        mvol = num(music.get("vol"), "music vol", 0, 2, 0.25)
        inputs += ["-stream_loop", "-1", "-i", str(files[music["src"]]["path"])]
        mi = inputs.count("-i") - 1  # index of the music input just added (caption PNGs may come before it)
        fade_out = min(2.0, total)
        chains.append(f"[{mi}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,atrim=end={total:.3f},"
                      f"asetpts=PTS-STARTPTS,volume={mvol},afade=t=in:d=1,afade=t=out:st={max(total - fade_out, 0):.3f}:d={fade_out:.3f}[mus]")
        if music.get("duck"):
            chains.append(f"[{alabel}]asplit=2[acm][acs]")
            chains.append("[mus][acs]sidechaincompress=threshold=0.02:ratio=10:attack=20:release=500:makeup=1[musd]")
            chains.append("[acm][musd]amix=inputs=2:duration=first:normalize=0[amix]")
        else:
            chains.append(f"[{alabel}][mus]amix=inputs=2:duration=first:normalize=0[amix]")
        alabel = "amix"

    extra_audio += cfx.sfx(plan, files, inputs, chains, total, die, num)
    if extra_audio:
        chains.append(f"[{alabel}]" + "".join(f"[{x}]" for x in extra_audio)
                      + f"amix=inputs={len(extra_audio) + 1}:duration=first:normalize=0[xmix]")
        alabel = "xmix"

    for k, o in enumerate(plan.get("overlays") or []):  # alpha videos made by overlay_render.py
        if o.get("src") not in files or not files[o["src"]]["video"]:
            die(f"overlay {k + 1}: src must be a media key of an alpha video (.webm or .mov)")
        at = num(o.get("at"), f"overlay {k + 1} at", 0, total, 0)
        oi = inputs.count("-i")
        opath = files[o["src"]]["path"]
        if opath.suffix.lower() == ".webm":  # the native VP9 decoder drops alpha
            inputs += ["-c:v", "libvpx-vp9"]
        inputs += ["-i", str(opath)]
        chains.append(f"[{oi}:v]format=yuva420p,fps={fps},scale={W}:{H},setpts=PTS-STARTPTS+{at:.3f}/TB[ov{k}]")
        chains.append(f"[{vlabel}][ov{k}]overlay=eof_action=pass:format=auto[vov{k}]")
        vlabel = f"vov{k}"

    # loudnorm gives NaN (AAC then fails) on silence shorter than about 3 s: pad short edits, cut back after
    pad, cut = ("apad=whole_dur=4,", f",atrim=end={total:.3f}") if total < 4 else ("", "")
    chains.append(f"[{alabel}]{pad}loudnorm=I=-16:TP=-1.5:LRA=11{cut}[aout]")
    tail = "scale=trunc(iw/4)*2:trunc(ih/4)*2," if preview else ""
    chains.append(f"[{vlabel}]{tail}format=yuv420p[vout]")
    if maps is not None:
        moments = [float(e["at"]) + float(e.get("dur") or 0.5) / 2 for e in plan.get("fx") or []] + layer_moments
        for i in range(1, n):  # middle of each transition
            t = clips[i].get("trans") or default_trans
            if t:
                moments.append(starts[i] + float(t.get("dur") or 0.4) / 2)
        maps.update(clip_map=clip_map, starts=starts, total=total, moments=moments,
                    names=[Path(media[c["src"]]).name for c in clips])
    return inputs, ";\n".join(chains), total, fps


def map_words(transcript, src, clip_map, starts, total):
    """Transcript words (SOURCE seconds) -> [{text,start,end}] in OUTPUT seconds, through trims, speed and joins."""
    try:
        data = json.loads(Path(transcript).read_text(encoding="utf-8"))
        words = [w for seg in data["segments"] for w in seg["words"] if w.get("w")]
    except (OSError, ValueError, KeyError, TypeError) as error:
        die(f"cannot read transcript words: {error}")
    out = []
    for w in words:
        s, e = float(w["s"]), float(w["e"])
        mid = (s + e) / 2
        for cm, st in zip(clip_map, starts):
            if cm is None or cm[0] != src or not cm[1] <= mid <= cm[2]:
                continue
            a, b = max(s, cm[1]), min(e, cm[2])
            start, end = st + (a - cm[1]) / cm[3], st + (b - cm[1]) / cm[3]
            if start < total:
                out.append({"text": w["w"], "start": round(start, 3), "end": round(min(end, total), 3)})
    out.sort(key=lambda x: x["start"])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("mediadir")
    ap.add_argument("out")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--moments")
    ap.add_argument("--src-moments")
    ap.add_argument("--words")
    ap.add_argument("--words-src", default="a")
    ap.add_argument("--words-out")
    ap.add_argument("--words-only", action="store_true")
    args = ap.parse_args()
    try:
        plan = json.loads(Path(args.plan).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        die(f"cannot read plan: {error}")
    with tempfile.TemporaryDirectory() as tmp:
        maps = {}
        inputs, graph, total, fps = build(plan, args.mediadir, args.preview, tmp, maps)
        if args.words:
            if not args.words_out:
                die("--words needs --words-out")
            mapped = map_words(args.words, args.words_src, maps["clip_map"], maps["starts"], total)
            Path(args.words_out).write_text(json.dumps(mapped, ensure_ascii=False), encoding="utf-8")
            print(f"mapped {len(mapped)} words into {Path(args.words_out).name} (output seconds, edit is {total:.2f}s)")
            if args.words_only:
                return
        if args.moments:
            moments = list(maps["moments"])
            src = json.loads(Path(args.src_moments).read_text(encoding="utf-8")) if args.src_moments else {}
            for cm, st, name in zip(maps["clip_map"], maps["starts"], maps["names"]):
                if cm:  # a moment inside a source clip, mapped through trim and speed
                    moments += [st + (t - cm[1]) / cm[3] for t in src.get(name, []) if cm[1] <= t <= cm[2]]
            Path(args.moments).write_text(json.dumps(sorted(round(t, 2) for t in moments if 0 <= t < total)), encoding="utf-8")
        script = Path(tmp) / "graph.txt"
        script.write_text(graph, encoding="utf-8")
        quality = ["-preset", "veryfast", "-crf", "28"] if args.preview else ["-preset", "medium", "-crf", "18", "-maxrate", "20M", "-bufsize", "40M"]
        cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"] + inputs + [
            "-filter_complex_script", str(script), "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264"] + quality + ["-pix_fmt", "yuv420p", "-r", str(fps), "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-movflags", "+faststart", args.out]
        if args.dry:
            print(graph)
            print(" ".join(cmd))
            return
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode:
            sys.exit("ffmpeg failed:\n" + r.stderr[-1500:] + "\n--- filter graph ---\n" + graph[-1500:])
        if r.stderr.strip():
            print("ffmpeg warnings:\n" + r.stderr.strip()[-600:])
    got = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", args.out],
                               capture_output=True, text=True).stdout.strip() or 0)
    verdict = "OK" if abs(got - total) < 0.35 else "MISMATCH"
    print(f"wrote {args.out}: {got:.2f}s, planned {total:.2f}s ({verdict}){' [preview]' if args.preview else ''}")


if __name__ == "__main__":
    main()
