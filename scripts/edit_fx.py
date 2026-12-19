"""CapCut-like powers of edit_run.py (project capcut-upgrade). Pure filter-graph builders; `die` and `num` come from edit_run.

Clip fields: reverse, freeze{at,dur}, rotate 90|180|270, flip h|v|hv, crop [x0,y0,x1,y1], fit "blur", filter, lut, denoise, stabilize, ramp [speeds].
Top level:   layers[{src,at,dur,in,box|scale+pos,keys,chroma,mask,blend,opacity,vol}], sfx[{src,at,vol}], texts/subs "style".
"""
import re

FILTERS = {
    "warm": "colorbalance=rm=0.12:gm=0.02:bm=-0.12",
    "cool": "colorbalance=rm=-0.1:bm=0.12",
    "bw": "hue=s=0,eq=contrast=1.1",
    "vintage": "curves=preset=vintage",
    "cinema": "colorbalance=rs=-0.1:bs=0.12:rh=0.1:bh=-0.1,eq=contrast=1.08:saturation=1.05",
    "vivid": "eq=saturation=1.35:contrast=1.08",
    "fade": "curves=all='0/0.08 1/0.92'",
    "sharp": "unsharp=5:5:1.5",
    "blur": "gblur=sigma=12",
    "vignette": "vignette",
}
STYLES = {
    "box": {"color": "#ffffff", "bg": "#00000099"},
    "clean": {"color": "#ffffff", "bg": "#00000000", "border": 2},
    "outline": {"color": "#ffffff", "bg": "#00000000", "border": 6},
    "yellow": {"color": "#ffe500", "bg": "#00000000", "border": 6},
    "title": {"color": "#ffffff", "bg": "#00000000", "border": 8, "pos": "center", "size": 120},
}
BLENDS = ("screen", "multiply", "addition", "darken", "lighten", "difference")
SEGMENTS = 12


def text_style(t, die):
    name = t.get("style") or "box"
    if name not in STYLES:
        die(f"text style must be one of {sorted(STYLES)}")
    return {**STYLES[name], **{k: v for k, v in t.items() if v is not None}}


def pre_filters(c, label, die, num):
    """Filters on the source picture, before speed and fit."""
    f = []
    box = c.get("crop")
    if box is not None:
        if not (isinstance(box, list) and len(box) == 4):
            die(f"{label}: crop must be [x0, y0, x1, y1] as fractions")
        x0, y0, x1, y1 = (num(v, f"{label} crop", 0, 1) for v in box)
        if x1 - x0 < 0.05 or y1 - y0 < 0.05:
            die(f"{label}: crop needs x0 < x1 and y0 < y1")
        f.append(f"crop=trunc(iw*{x1 - x0:.5f}/2)*2:trunc(ih*{y1 - y0:.5f}/2)*2:iw*{x0:.5f}:ih*{y0:.5f}")
    rot = c.get("rotate")
    if rot not in (None, 0, 90, 180, 270):
        die(f"{label}: rotate must be 90, 180 or 270")
    f += {90: ["transpose=1"], 180: ["hflip", "vflip"], 270: ["transpose=2"]}.get(rot, [])
    flip = c.get("flip")
    if flip not in (None, "h", "v", "hv"):
        die(f"{label}: flip must be h, v or hv")
    f += [{"h": "hflip", "v": "vflip"}[x] for x in (flip or "")]
    if c.get("stabilize"):
        f.append("deshake")
    if c.get("denoise"):
        f.append("hqdn3d=8:6:12:9")
    return f


def look_filters(c, label, files, die):
    f = []
    name = c.get("filter")
    if name is not None:
        if name not in FILTERS:
            die(f"{label}: filter must be one of {sorted(FILTERS)}")
        f.append(FILTERS[name])
    lut = c.get("lut")
    if lut is not None:
        if lut not in files or files[lut]["path"].suffix.lower() != ".cube":
            die(f"{label}: lut must be a media key of a .cube file")
        path = str(files[lut]["path"])
        if not re.fullmatch(r"[A-Za-z0-9_./-]+", path):
            die(f"{label}: lut file name has unsupported characters")
        f.append(f"lut3d=file='{path}'")
    return f


def blur_fit(i, W, H):
    """Whole picture in the middle, a blurred full-frame copy behind it (for a wrong aspect ratio)."""
    return (f"split=2[bq{i}][fq{i}];[bq{i}]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},gblur=sigma=30[bb{i}];"
            f"[fq{i}]scale={W}:{H}:force_original_aspect_ratio=decrease[ff{i}];[bb{i}][ff{i}]overlay=(W-w)/2:(H-h)/2")


def ramp(c, i, length, die, num):
    """Speed curve: `ramp` speeds spread evenly over the clip, applied in short steps. -> (video, audio, duration)."""
    pts = c["ramp"]
    if not (isinstance(pts, list) and 2 <= len(pts) <= 8):
        die(f"clip {i + 1}: ramp must be 2 to 8 speeds")
    pts = [num(v, f"clip {i + 1} ramp speed", 0.25, 4) for v in pts]
    speeds = []
    for k in range(SEGMENTS):
        pos = (k + 0.5) / SEGMENTS * (len(pts) - 1)
        j = min(int(pos), len(pts) - 2)
        speeds.append(pts[j] + (pts[j + 1] - pts[j]) * (pos - j))
    step = length / SEGMENTS
    total = sum(step / s for s in speeds)

    def graph(a):
        split, trim, pre = ("asplit", "atrim", "a") if a else ("split", "trim", "")
        head = f"{split}={SEGMENTS}" + "".join(f"[{pre}ra{i}_{k}]" for k in range(SEGMENTS))
        parts = []
        for k, s in enumerate(speeds):
            tempo = ""
            if a:
                x, chain = s, []
                while x > 2.0:
                    chain.append("atempo=2.0")
                    x /= 2.0
                while x < 0.5:
                    chain.append("atempo=0.5")
                    x *= 2.0
                tempo = ",asetpts=PTS-STARTPTS," + ",".join(chain + [f"atempo={x:.5f}"])
            else:
                tempo = f",setpts=(PTS-STARTPTS)/{s:.5f}"
            parts.append(f"[{pre}ra{i}_{k}]{trim}={k * step:.4f}:{(k + 1) * step:.4f}{tempo}[{pre}rb{i}_{k}]")
        tail = "".join(f"[{pre}rb{i}_{k}]" for k in range(SEGMENTS)) + f"concat=n={SEGMENTS}:v={0 if a else 1}:a={1 if a else 0}"
        return ";".join([head] + parts + [tail])

    return graph(False), graph(True), total


def freeze(c, i, d, fps, die, num):
    """Hold one frame: {\"at\": seconds inside the clip, \"dur\": hold}. -> (video, audio, added seconds)."""
    fr = c["freeze"]
    if not isinstance(fr, dict):
        die(f"clip {i + 1}: freeze must be {{at, dur}}")
    at = num(fr.get("at"), f"clip {i + 1} freeze at", 0.05, max(d - 0.05, 0.05))
    hold = num(fr.get("dur"), f"clip {i + 1} freeze dur", 0.1, 10, 1.0)
    video = (f"split=2[za{i}][zb{i}];[za{i}]trim=0:{at:.3f},setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration={hold:.3f}[zc{i}];"
             f"[zb{i}]trim=start={at:.3f},setpts=PTS-STARTPTS[zd{i}];[zc{i}][zd{i}]concat=n=2:v=1:a=0,fps={fps}")
    audio = (f"asplit=2[aza{i}][azb{i}];[aza{i}]atrim=0:{at:.3f},asetpts=PTS-STARTPTS,apad=pad_dur={hold:.3f}[azc{i}];"
             f"[azb{i}]atrim=start={at:.3f},asetpts=PTS-STARTPTS[azd{i}];[azc{i}][azd{i}]concat=n=2:v=0:a=1")
    return video, audio, hold


def keyframes(keys, field, default, var, die, num, lo, hi):
    """Piecewise linear ffmpeg expression of `field` over time variable `var` (seconds since the layer starts)."""
    pts = [(num(k.get("t"), "key t", 0, 3600), num(k.get(field), f"key {field}", lo, hi, default)) for k in keys]
    if pts != sorted(pts, key=lambda p: p[0]):
        die("layer keys must be in time order")
    expr = f"{pts[-1][1]:.5f}"
    for (t0, v0), (t1, v1) in reversed(list(zip(pts, pts[1:]))):
        span = max(t1 - t0, 0.001)
        expr = f"if(lt({var},{t1:.3f}),{v0:.5f}+({v1 - v0:.5f})*clip(({var}-{t0:.3f})/{span:.3f},0,1),{expr})"
    return expr


def layers(plan, files, inputs, chains, vlabel, W, H, fps, total, die, num):
    """Pictures/videos over the edit: PiP, split screen, green screen, mask, blend, keyframes.
    -> (video label, audio labels, moments)."""
    audio, moments = [], []
    items = plan.get("layers") or []
    if not isinstance(items, list) or len(items) > 8:
        die("layers must be a list of at most 8")
    for k, L in enumerate(items):
        label = f"layer {k + 1}"
        if L.get("src") not in files or not files[L["src"]]["video"]:
            die(f"{label}: src must be a media key of a picture or video")
        info = files[L["src"]]
        at = num(L.get("at"), f"{label} at", 0, total, 0)
        start = num(L.get("in"), f"{label} in", 0, 86400, 0)
        room = total - at if info["image"] else min(total - at, info["duration"] - start)
        dur = min(num(L.get("dur"), f"{label} dur", 0.05, 3600, max(room, 0.05)), max(room, 0.05))
        idx = inputs.count("-i")
        if info["image"]:
            inputs += ["-loop", "1", "-framerate", str(fps), "-t", f"{dur:.3f}", "-i", str(info["path"])]
        else:
            if info["path"].suffix.lower() == ".webm":  # the native VP9 decoder drops alpha
                inputs += ["-c:v", "libvpx-vp9"]
            inputs += ["-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", str(info["path"])]
        opacity = num(L.get("opacity"), f"{label} opacity", 0, 1, 1.0)
        f = ["setpts=PTS-STARTPTS", f"fps={fps}"] + pre_filters(L, label, die, num)
        mode = L.get("blend")
        keys = L.get("keys") or []
        box = L.get("box")
        if box is not None and not (isinstance(box, list) and len(box) == 4):
            die(f"{label}: box must be [x, y, w, h] as fractions of the frame")
        if mode is not None:
            if mode not in BLENDS:
                die(f"{label}: blend must be one of {list(BLENDS)}")
            f += [f"scale={W}:{H}:force_original_aspect_ratio=increase", f"crop={W}:{H}", "setsar=1",
                  f"tpad=start_duration={at:.3f}:stop_mode=clone:stop_duration={total:.3f}", f"trim=duration={total:.3f}", "format=gbrp"]
            chains.append(f"[{idx}:v]" + ",".join(f) + f"[ly{k}]")
            chains.append(f"[{vlabel}]format=gbrp[lb{k}]")
            chains.append(f"[lb{k}][ly{k}]blend=all_mode={mode}:all_opacity={opacity}:enable='between(t,{at:.3f},{at + dur:.3f})',"
                          f"format=yuv420p[lv{k}]")
        else:
            if box is not None:
                x, y, bw, bh = (num(v, f"{label} box", 0, 1) for v in box)
                wpx, hpx = max(int(W * bw) // 2 * 2, 2), max(int(H * bh) // 2 * 2, 2)
                f += [f"scale={wpx}:{hpx}:force_original_aspect_ratio=increase", f"crop={wpx}:{hpx}"]
            else:
                scale = num(L.get("scale"), f"{label} scale", 0.05, 2, 1.0 if L.get("chroma") else 0.4)
                f.append(f"scale={max(int(W * scale) // 2 * 2, 2)}:-2")
            f.append("setsar=1")
            key = L.get("chroma")
            if key is not None:
                color = str(key.get("color", "#00ff00"))
                if not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
                    die(f"{label}: chroma color must look like #00ff00")
                sim = num(key.get("similarity"), f"{label} chroma similarity", 0.01, 1, 0.15)
                soft = num(key.get("blend"), f"{label} chroma blend", 0, 1, 0.05)
                f += ["format=yuva420p", f"chromakey=0x{color[1:]}:{sim}:{soft}"]
            f.append("format=rgba")
            mask = L.get("mask")
            animated = any("opacity" in p for p in keys)
            if mask not in (None, "circle", "rounded"):
                die(f"{label}: mask must be circle or rounded")
            if mask or animated:
                a = "alpha(X,Y)"
                if mask == "circle":
                    a += "*lte(hypot(X-W/2,Y-H/2),min(W,H)/2)"
                elif mask == "rounded":
                    a += "*lte(hypot(max(abs(X-W/2)-(W/2-min(W,H)*0.12),0),max(abs(Y-H/2)-(H/2-min(W,H)*0.12),0)),min(W,H)*0.12)"
                if animated:
                    a += "*(" + keyframes(keys, "opacity", opacity, "T", die, num, 0, 1) + ")"
                f.append(f"geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='{a}'")
            if opacity < 1 and not animated:
                f.append(f"colorchannelmixer=aa={opacity}")
            if any("scale" in p for p in keys):
                s = keyframes(keys, "scale", 1.0, "t", die, num, 0.05, 4)
                f.append(f"scale=w='max(trunc(iw*({s})/2)*2,2)':h=-2:eval=frame")
            f.append(f"setpts=PTS+{at:.3f}/TB")
            chains.append(f"[{idx}:v]" + ",".join(f) + f"[ly{k}]")
            pos = L.get("pos") or [0.5, 0.5]
            cx, cy = num(pos[0], f"{label} pos x", -1, 2), num(pos[1], f"{label} pos y", -1, 2)
            var = f"(t-{at:.3f})"
            if any("x" in p or "y" in p for p in keys):
                ox = f"W*({keyframes(keys, 'x', cx, var, die, num, -1, 2)})-w/2"
                oy = f"H*({keyframes(keys, 'y', cy, var, die, num, -1, 2)})-h/2"
            elif box is not None:
                ox, oy = str(int(W * box[0])), str(int(H * box[1]))
            else:
                ox, oy = f"W*{cx}-w/2", f"H*{cy}-h/2"
            chains.append(f"[{vlabel}][ly{k}]overlay=x='{ox}':y='{oy}':eof_action=pass:format=auto:"
                          f"enable='between(t,{at:.3f},{at + dur:.3f})',format=yuv420p[lv{k}]")
        vlabel = f"lv{k}"
        moments.append(at + dur / 2)
        vol = num(L.get("vol"), f"{label} vol", 0, 4, 0)
        if vol and info["audio"] and not info["image"]:
            audio.append(delayed(chains, idx, f"lya{k}", at, vol))
    return vlabel, audio, moments


def delayed(chains, idx, name, at, vol):
    chains.append(f"[{idx}:a]asetpts=PTS-STARTPTS,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,"
                  f"volume={vol},adelay={int(at * 1000)}:all=1[{name}]")
    return name


def sfx(plan, files, inputs, chains, total, die, num):
    out = []
    items = plan.get("sfx") or []
    if not isinstance(items, list) or len(items) > 30:
        die("sfx must be a list of at most 30")
    for k, s in enumerate(items):
        if s.get("src") not in files or not files[s["src"]]["audio"]:
            die(f"sfx {k + 1}: src must be a media key of a sound file")
        at = num(s.get("at"), f"sfx {k + 1} at", 0, total)
        vol = num(s.get("vol"), f"sfx {k + 1} vol", 0, 4, 1.0)
        idx = inputs.count("-i")
        inputs += ["-i", str(files[s["src"]]["path"])]
        out.append(delayed(chains, idx, f"sfx{k}", at, vol))
    return out
