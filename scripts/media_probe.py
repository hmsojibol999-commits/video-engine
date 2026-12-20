#!/usr/bin/env python3
"""Media probe (project video-editor-engine, task 3). Runs in the render image (ffmpeg, ffprobe, pillow).

Usage: media_probe.py [--at 1.2,3.4] OUTDIR FILE [FILE ...]     --at: times that MUST be in the frame sheet (effects, transitions)
For each file it measures what Claude needs to plan an edit WITHOUT watching the video:
  kind (video / photo / audio), size, duration, fps, orientation (phone rotation handled), audio yes/no,
  loudness (LUFS) and peak, silent spans, scene cuts, and a contact sheet of a few small key frames.
Writes OUTDIR/probe.json (all numbers), OUTDIR/summary.txt (short text for Claude) and OUTDIR/<name>_frames.jpg.
Nothing is guessed: a step that fails is reported as 'not measured: <why>'.
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".heic"}
SCENE_THRESHOLD = 0.3
MAX_FRAMES = 12
THUMB_W = 360
AT = []  # set by --at


def run(cmd, check=False):
    return subprocess.run(cmd, capture_output=True, text=True, check=check)


def ffprobe(path):
    r = run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)])
    if r.returncode:
        raise RuntimeError("ffprobe failed: " + r.stderr.strip()[:200])
    return json.loads(r.stdout)


def rotation_of(stream):
    rot = 0
    for side in stream.get("side_data_list") or []:
        if "rotation" in side:
            rot = int(round(float(side["rotation"]))) % 360
    tag = (stream.get("tags") or {}).get("rotate")
    if tag:
        rot = int(tag) % 360
    return rot


def basic(path):
    data = ffprobe(path)
    fmt = data.get("format", {})
    video = next((s for s in data["streams"] if s["codec_type"] == "video" and not (s.get("disposition") or {}).get("attached_pic")), None)
    audio = next((s for s in data["streams"] if s["codec_type"] == "audio"), None)
    info = {"file": path.name, "bytes": int(fmt.get("size") or path.stat().st_size)}
    is_photo = path.suffix.lower() in IMAGE_EXT
    if is_photo:
        from PIL import Image, ImageOps
        img = ImageOps.exif_transpose(Image.open(path))
        w, h = img.size
        info.update(kind="photo", w=w, h=h, orientation="vertical" if h > w else "horizontal" if w > h else "square")
        return info, None
    info["kind"] = "video" if video else "audio"
    info["duration"] = round(float(fmt.get("duration") or 0), 2)
    if video:
        w, h = int(video["width"]), int(video["height"])
        rot = rotation_of(video)
        if rot in (90, 270):
            w, h = h, w
        num, _, den = (video.get("avg_frame_rate") or "0/1").partition("/")
        fps = float(num) / float(den) if float(den or 0) else 0.0
        info.update(w=w, h=h, rotation=rot, fps=round(fps, 2), codec=video.get("codec_name"),
                    orientation="vertical" if h > w else "horizontal" if w > h else "square")
    if audio:
        info["audio"] = {"codec": audio.get("codec_name"), "channels": audio.get("channels"), "rate": int(audio.get("sample_rate") or 0)}
    else:
        info["audio"] = None
    return info, video


def audio_stats(path):
    """Loudness, peak and silent spans in one ffmpeg pass."""
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af",
             "ebur128=peak=true:framelog=quiet,silencedetect=noise=-35dB:d=0.4", "-f", "null", "-"])
    text = r.stderr
    lufs = re.findall(r"^\s+I:\s+(-?[\d.]+) LUFS", text, re.M)
    peak = re.findall(r"^\s+Peak:\s+(-?[\d.]+) dBFS", text, re.M)
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", text)]
    ends = [float(x) for x in re.findall(r"silence_end: (-?[\d.]+)", text)]
    spans = [[round(max(s, 0), 2), round(e, 2)] for s, e in zip(starts, ends)]
    if len(starts) > len(ends):  # silence runs to the end of the file
        spans.append([round(max(starts[-1], 0), 2), None])
    out = {"silent_spans": spans}
    if lufs:
        out["lufs"] = float(lufs[-1])
    if peak:
        out["peak_dbfs"] = float(peak[-1])
    return out


def scene_cuts(path):
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-an", "-vf",
             f"scale=320:-2,select='gt(scene,{SCENE_THRESHOLD})',metadata=print:file=-", "-f", "null", "-"])
    times = [float(x) for x in re.findall(r"pts_time:(-?[\d.]+)", r.stdout)]
    return [round(t, 2) for t in times if t > 0.2]


def pick_times(duration, cuts):
    first = 0.3 if duration > 0.6 else 0.0
    after = [round(c + 0.15, 2) for c in cuts if c + 0.15 < duration - 0.05]
    if len(after) > MAX_FRAMES - 1:  # too many cuts: take them evenly
        step = len(after) / (MAX_FRAMES - 1)
        after = [after[int(i * step)] for i in range(MAX_FRAMES - 1)]
    picked = [first] + after
    fill = MAX_FRAMES - len(picked)
    for i in range(1, fill + 1):
        t = round(duration * i / (fill + 1), 2)
        if t < duration - 0.05 and all(abs(t - p) >= 1.0 for p in picked):
            picked.append(t)
    return sorted(picked)


def with_must(duration, times, must):
    """Puts the asked moments into the sheet; the other frames fill the room that is left."""
    must = sorted({round(t, 2) for t in must if 0 <= t < duration - 0.02})
    if len(must) > MAX_FRAMES:
        must = [must[int(i * len(must) / MAX_FRAMES)] for i in range(MAX_FRAMES)]
    rest = [t for t in times if all(abs(t - m) >= 0.3 for m in must)]
    room = MAX_FRAMES - len(must)
    if len(rest) > room:
        rest = [rest[int(i * len(rest) / room)] for i in range(room)]
    return sorted(must + rest)


def contact_sheet(thumbs, out_path):
    from PIL import Image, ImageDraw, ImageFont
    if not thumbs:
        return False
    try:
        font = ImageFont.load_default(size=16)
    except TypeError:
        font = ImageFont.load_default()
    cols = 4 if len(thumbs) > 4 else len(thumbs)
    rows = (len(thumbs) + cols - 1) // cols
    tiles = [(label, Image.open(p).convert("RGB")) for label, p in thumbs]
    cell_h = max(t.size[1] for _, t in tiles) + 22
    sheet = Image.new("RGB", (cols * THUMB_W, rows * cell_h), (20, 20, 20))
    draw = ImageDraw.Draw(sheet)
    for i, (label, tile) in enumerate(tiles):
        x, y = (i % cols) * THUMB_W, (i // cols) * cell_h
        sheet.paste(tile, (x, y + 22))
        draw.text((x + 6, y + 2), label, fill=(255, 255, 255), font=font)
    sheet.save(out_path, "JPEG", quality=70)
    return True


def key_frames(path, info, cuts, out_dir):
    """Small frames as one contact sheet. Returns (file name, times) or (None, reason)."""
    stem = Path(info["file"]).stem
    sheet = out_dir / f"{stem}_frames.jpg"
    with tempfile.TemporaryDirectory() as tmp:
        thumbs = []
        times = [0.0] if info["kind"] == "photo" else with_must(info["duration"], pick_times(info["duration"], cuts), AT)
        for i, t in enumerate(times):
            target = Path(tmp) / f"f{i:02d}.jpg"
            cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
            if info["kind"] != "photo":
                cmd += ["-ss", str(t)]
            cmd += ["-i", str(path), "-frames:v", "1", "-vf", f"scale={THUMB_W}:-2", "-q:v", "4", str(target)]
            run(cmd)
            if target.exists():
                thumbs.append((f"{t:.2f}s FX" if t in AT else f"{t:.1f}s", target))
        if contact_sheet(thumbs, sheet):
            return sheet.name, times
    return None, "no frame could be extracted"


def probe_one(path, out_dir):
    info, _ = basic(path)
    notes = []
    if info["kind"] == "video":
        try:
            info["cuts"] = scene_cuts(path)
        except Exception as error:  # report, never guess
            info["cuts"] = None
            notes.append(f"cuts not measured: {error}")
    if info.get("audio"):
        info["audio"].update(audio_stats(path))
    if info["kind"] in ("video", "photo"):
        sheet, times = key_frames(path, info, info.get("cuts") or [], out_dir)
        info["frames_file"], info["frame_times"] = sheet, times if sheet else None
        if not sheet:
            notes.append(f"frames not made: {times}")
    info["notes"] = notes
    return info


def line(info):
    if info["kind"] == "photo":
        return f"{info['file']}: photo {info['w']}x{info['h']} {info['orientation']}, {info['bytes'] // 1024} KB"
    head = f"{info['file']}: {info['kind']}, {info['duration']}s, {info['bytes'] / 1e6:.1f} MB"
    if "w" in info:
        head += f", {info['w']}x{info['h']} {info['orientation']} {info['fps']}fps {info['codec']}"
        if info.get("rotation"):
            head += f" (phone rotation {info['rotation']})"
    audio = info.get("audio")
    if audio:
        head += f"\n  audio {audio['codec']} {audio['channels']}ch"
        if "lufs" in audio:
            head += f", {audio['lufs']} LUFS, peak {audio.get('peak_dbfs', '?')} dBFS"
        spans = audio.get("silent_spans") or []
        head += "; silent: " + (", ".join(f"{s}-{e if e is not None else 'end'}" for s, e in spans[:12]) if spans else "none")
    elif info["kind"] == "video":
        head += "\n  no audio track"
    if info.get("cuts") is not None and info["kind"] == "video":
        head += "\n  scene cuts at: " + (", ".join(str(c) for c in info["cuts"][:30]) if info["cuts"] else "none found")
    if info.get("frames_file"):
        head += f"\n  frames: {info['frames_file']} at {', '.join(str(t) for t in info['frame_times'])}s"
    for note in info.get("notes") or []:
        head += f"\n  {note}"
    return head


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--at":
        AT.extend(round(float(t), 2) for t in sys.argv[2].split(",") if t)
        del sys.argv[1:3]
    if len(sys.argv) < 3:
        sys.exit("usage: media_probe.py OUTDIR FILE [FILE ...]")
    out_dir = Path(sys.argv[1])
    out_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for name in sys.argv[2:]:
        path = Path(name)
        try:
            results.append(probe_one(path, out_dir))
        except Exception as error:
            results.append({"file": path.name, "kind": "unknown", "error": str(error)[:300]})
    (out_dir / "probe.json").write_text(json.dumps(results, indent=1))
    text = "\n".join(line(r) if "error" not in r else f"{r['file']}: not measured: {r['error']}" for r in results)
    (out_dir / "summary.txt").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
