#!/usr/bin/env python3
"""Runner side of the editing engine (project video-editor-engine). Runs in the render image.

Env: MODE (probe | transcribe | render | import | share), MEDIA_ID, JOB_ID (32 hex), PAYLOAD (json), GH_TOKEN, GITHUB_REPOSITORY.
  import      download a Google Drive file (Anyone with the link) into a NEW draft MEDIA_ID  payload: {"drive_id":"<id>","name":"clip.mp4"}
  share       copy one rendered mp4 of the draft into a PUBLIC release, store the link   payload: {"file":"result-<job>-x-final.mp4"}
  probe       measure every file of the draft, key frame sheets                       payload: {}
  transcribe  words with times + subtitle lines of one file                          payload: {"file":"clip.mp4","lang":"auto","model":"small","src":"a"}
  render      edit plan -> mp4 (preview = half size and fast)                        payload: {"plan":{...},"preview":true,"name":"edit1","pre":[steps]}
    pre = optional steps run BEFORE the plan, in order (max 12); each makes one file in the draft's media folder that later steps and the plan can use by name:
      {"type":"parallax","photo":"p.jpg","out":"par.mp4","dur":4,"size":"1080x1920","focus":"0.5,0.4"}   photo -> clip (rembg; silent sound added)
      {"type":"crop","photo":"p.jpg","out":"pc.jpg","box":[0,0.36,0.84,0.8]}                    cut a picture area out of a photo or screenshot (fractions x0,y0,x1,y1)
      {"type":"edit","out":"ea.mp4","plan":{...}}                                                    an edit_run plan -> clip (plan fx punch/shake/glitch live here)
      {"type":"join","a":"ea.mp4","b":"eb.mp4","out":"ab.mp4","name":"crosswarp","dur":0.8,"ease":"inOut"}   GL transition between two clips of the same size and fps
      {"type":"overlay","out":"k.webm","size":"1080x1920","html":"<seek(t) page>"}                   alpha overlay (FX.kinetic etc.)
      {"type":"autocut","video":"a.mp4","out":"cut.mp4","db":-35,"min":0.5,"size":"1080x1920"}          silent parts removed
      {"type":"beatsync","music":"m.mp3","sources":["a.mp4","p.jpg"],"out":"bs.mp4","every":2,"dur":30,"size":"1080x1920"}  cuts on the beat
      {"type":"rmbg","video":"a.mp4","out":"a_cut.webm"}                                             video background removed (<=10 s; use as a plan layer)
      {"type":"words","out":"w1.json","plan":{...},"transcript":"result-<job>-transcript.json","src":"a"}      transcript words -> OUTPUT seconds of that plan (plan WITHOUT overlays)
    An overlay html may hold the text __WORDS__ (e.g. const W=__WORDS__;) and then needs "words":"w1.json": the mapped words are put in its place.
    An out name must be new (nothing is overwritten). In preview, sizes are halved so all parts match.
All results are put into the PRIVATE draft release MEDIA_ID as result-<JOB_ID>-<name> files; the last one is
result-<JOB_ID>-status.json (its presence means the job finished). Nothing about the media is printed:
the repo and its Actions logs are public.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

MODE = os.environ.get("MODE", "")
MEDIA_ID = os.environ.get("MEDIA_ID", "")
JOB_ID = os.environ.get("JOB_ID", "")
OUT, UP, MEDIA = Path("out"), Path("out/up"), Path("media")
PY = sys.executable


def run(cmd, cwd=None):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, cwd=cwd)
    if r.returncode:
        raise RuntimeError((r.stderr or r.stdout).strip()[-400:] or f"{Path(str(cmd[1])).name} failed")
    return r


def stash(src, name):
    target = UP / f"result-{JOB_ID}-{name}"
    shutil.copyfile(src, target)
    return target


def do_import(payload):
    drive_id = str(payload.get("drive_id", ""))
    name = media_name(payload.get("name", "clip.mp4"), "import")
    if not re.fullmatch(r"[A-Za-z0-9_-]{20,80}", drive_id):
        raise RuntimeError("bad Drive id")
    MEDIA.mkdir(parents=True, exist_ok=True)
    target = MEDIA / name
    run(["gdown", drive_id, "-O", target])
    if not target.is_file() or target.stat().st_size == 0:
        raise RuntimeError("the download is empty")
    info = json.loads(run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,codec_name,width,height", "-of", "json", target]).stdout)
    video = [s for s in info.get("streams", []) if s.get("codec_type") == "video"]
    if not video:
        raise RuntimeError("the downloaded file has no picture: is the Drive link set to 'Anyone with the link'?")
    run([PY, "scripts/media_fetch.py", "create", MEDIA_ID])
    run([PY, "scripts/media_fetch.py", "put", MEDIA_ID, target])
    v = video[0]
    text = f"imported {name}: {target.stat().st_size / 1e6:.1f} MB, {float(info.get('format', {}).get('duration') or 0):.1f} s, {v.get('codec_name')} {v.get('width')}x{v.get('height')}\nmedia_id {MEDIA_ID}\n"
    (OUT / "import.txt").write_text(text, encoding="utf-8")
    return [stash(OUT / "import.txt", "import.txt")]


def do_share(payload):
    name = str(payload.get("file", ""))
    if not re.fullmatch(r"result-[a-f0-9]{32}-[A-Za-z0-9_-]{1,60}\.mp4", name):
        raise RuntimeError("file must be a rendered result-<job id>-<name>.mp4")
    tag = f"share-{JOB_ID[:16]}"
    url = run([PY, "scripts/media_fetch.py", "share", MEDIA_ID, name, tag]).stdout.strip().splitlines()[-1]
    text = f"PUBLIC download link (anyone with it can download):\n{url}\nRemove it: edit_media delete, media_id {tag}\n"
    (OUT / "share.txt").write_text(text, encoding="utf-8")
    return [stash(OUT / "share.txt", "share.txt")]


def do_probe():
    names = sorted(p for p in MEDIA.iterdir() if p.is_file())
    run([PY, "scripts/media_probe.py", OUT / "probe", *names])
    return [stash(OUT / "probe" / "summary.txt", "summary.txt"), stash(OUT / "probe" / "probe.json", "probe.json")] + \
        [stash(f, f.name) for f in sorted((OUT / "probe").glob("*_frames.jpg"))]


def do_transcribe(payload):
    name = Path(str(payload.get("file", ""))).name
    lang, model, key = str(payload.get("lang", "auto")), str(payload.get("model", "small")), str(payload.get("src", "a"))
    if not (MEDIA / name).is_file():
        raise RuntimeError(f"file {name!r} is not in the draft")
    if not re.fullmatch(r"auto|[a-z]{2,3}", lang) or model not in {"tiny", "base", "small", "medium"} or not re.fullmatch(r"[A-Za-z0-9_]{1,20}", key):
        raise RuntimeError("bad lang, model or src")
    run([PY, "scripts/media_transcribe.py", MEDIA / name, OUT / "tr", "--lang", lang, "--model", model])
    lines = run([PY, "scripts/subs_from_transcript.py", OUT / "tr" / "transcript.json", key]).stdout
    (OUT / "tr" / "lines.json").write_text(lines, encoding="utf-8")
    return [stash(OUT / "tr" / n, n) for n in ("transcript.txt", "lines.json", "transcript.json")]


def number(value, what, lo, hi, default):
    v = default if value is None else value
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not lo <= v <= hi:
        raise RuntimeError(f"{what} must be a number from {lo} to {hi}")
    return v


def media_name(value, what, ext=None):
    n = str(value)
    if n != Path(n).name or not re.fullmatch(r"[A-Za-z0-9_.-]{1,60}", n) or (ext and not n.lower().endswith(ext)):
        raise RuntimeError(f"bad {what} file name")
    return n


def need(name):
    if not (MEDIA / name).is_file():
        raise RuntimeError(f"file {name!r} is not in the draft and no earlier step made it")
    return (MEDIA / name).resolve()


def size_arg(value, preview):
    m = re.fullmatch(r"(\d{2,4})x(\d{2,4})", str(value or "1080x1920"))
    if not m:
        raise RuntimeError("size must look like 1080x1920")
    w, h = int(m[1]), int(m[2])
    if preview:
        w, h = max(2, w // 2 // 2 * 2), max(2, h // 2 // 2 * 2)
    return f"{w}x{h}"


def last_line(r):
    lines = [x for x in r.stdout.strip().splitlines() if x.startswith(("wrote", "mapped"))]
    return lines[-1] if lines else ""


def duration_of(path):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]).stdout.strip() or 0)


def moment_args(moments, tmp):
    """edit_run options: write this plan's effect/transition moments to <tmp>-moments.json, knowing those of earlier clips."""
    Path(f"{tmp}-src.json").write_text(json.dumps(moments), encoding="utf-8")
    return ["--moments", f"{tmp}-moments.json", "--src-moments", f"{tmp}-src.json"]


def run_pre(steps, preview, moments):
    """Steps that make clips before the plan (parallax, edit, join, overlay). Returns short log lines."""
    if steps is None:
        return []
    if not isinstance(steps, list) or len(steps) > 12:
        raise RuntimeError("payload.pre must be a list of at most 12 steps")
    log = []
    for i, s in enumerate(steps):
        if not isinstance(s, dict) or s.get("type") not in {"parallax", "edit", "join", "overlay", "words", "crop", "autocut", "beatsync", "rmbg"}:
            raise RuntimeError(f"pre step {i + 1}: type must be parallax, edit, join, overlay, words, crop, autocut, beatsync or rmbg")
        kind = s["type"]
        out = media_name(s.get("out"), f"pre step {i + 1} out", {"overlay": ".webm", "rmbg": ".webm", "words": ".json", "crop": ".jpg"}.get(kind, ".mp4"))
        if (MEDIA / out).exists():
            raise RuntimeError(f"pre step {i + 1}: out name {out!r} is already used")
        target = (MEDIA / out).resolve()
        tmp = (OUT / f"pre{i}").resolve()
        if kind == "parallax":
            photo = need(media_name(s.get("photo"), "photo"))
            dur = number(s.get("dur"), "dur", 1, 15, 4)
            focus = str(s.get("focus", "0.5,0.4"))
            if not re.fullmatch(r"[0-9.]{1,5},[0-9.]{1,5}", focus):
                raise RuntimeError("focus must look like 0.5,0.4")
            r = run([PY, "scripts/photo_parallax.py", photo, f"{tmp}.mp4", "--dur", dur, "--size", size_arg(s.get("size"), preview), "--focus", focus])
            run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", f"{tmp}.mp4", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                 "-shortest", "-c:v", "copy", "-c:a", "aac", target])
        elif kind == "edit":
            if not isinstance(s.get("plan"), dict):
                raise RuntimeError(f"pre step {i + 1}: plan must be an object")
            Path(f"{tmp}.json").write_text(json.dumps(s["plan"], ensure_ascii=False), encoding="utf-8")
            r = run([PY, "scripts/edit_run.py", f"{tmp}.json", MEDIA.resolve(), target, *moment_args(moments, tmp)] + (["--preview"] if preview else []))
            moments[out] = json.loads(Path(f"{tmp}-moments.json").read_text(encoding="utf-8"))
        elif kind in ("autocut", "beatsync", "rmbg"):
            small = ["--preview"] if preview else []
            size = str(s.get("size") or "1080x1920")
            size_arg(size, False)
            if kind == "autocut":
                cmd = ["autocut", need(media_name(s.get("video"), "video")), target, "--db", number(s.get("db"), "db", -60, -10, -35),
                       "--min", number(s.get("min"), "min", 0.2, 5, 0.5), "--size", size, *small]
            elif kind == "beatsync":
                names = s.get("sources")
                if not isinstance(names, list) or not 1 <= len(names) <= 20:
                    raise RuntimeError(f"pre step {i + 1}: sources must be 1 to 20 file names")
                cmd = ["beatsync", need(media_name(s.get("music"), "music")), target, *[need(media_name(n, "source")) for n in names],
                       "--every", int(number(s.get("every"), "every", 1, 16, 2)), "--dur", number(s.get("dur"), "dur", 2, 180, 30),
                       "--size", size, *small]
            else:
                cmd = ["rmbg", need(media_name(s.get("video"), "video")), target]
            r = run([PY, "scripts/edit_auto.py", *cmd])
        elif kind == "words":
            if not isinstance(s.get("plan"), dict):
                raise RuntimeError(f"pre step {i + 1}: plan must be an object")
            tr, src = need(media_name(s.get("transcript"), "transcript", ".json")), str(s.get("src", "a"))
            if not re.fullmatch(r"[A-Za-z0-9_]{1,20}", src):
                raise RuntimeError(f"pre step {i + 1}: bad src key")
            Path(f"{tmp}.json").write_text(json.dumps(s["plan"], ensure_ascii=False), encoding="utf-8")
            r = run([PY, "scripts/edit_run.py", f"{tmp}.json", MEDIA.resolve(), f"{tmp}.mp4", "--words", tr, "--words-src", src,
                     "--words-out", target, "--words-only"])
        elif kind == "crop":
            photo = need(media_name(s.get("photo"), "photo"))
            box = s.get("box")
            if not (isinstance(box, list) and len(box) == 4 and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in box)):
                raise RuntimeError("crop box must be [x0, y0, x1, y1] as fractions of the picture")
            x0, y0, x1, y1 = (float(v) for v in box)
            if not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1):
                raise RuntimeError("crop box needs 0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1")
            r = run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", photo, "-vf",
                     f"crop=trunc(iw*{x1 - x0:.5f}/2)*2:trunc(ih*{y1 - y0:.5f}/2)*2:iw*{x0:.5f}:ih*{y0:.5f}", "-frames:v", "1", "-q:v", "2", target])
        elif kind == "join":
            a, b = need(media_name(s.get("a"), "a", ".mp4")), need(media_name(s.get("b"), "b", ".mp4"))
            name, ease = str(s.get("name", "crosswarp")), str(s.get("ease", "linear"))
            if not re.fullmatch(r"[A-Za-z0-9_]{1,30}", name) or not re.fullmatch(r"[A-Za-z]{2,12}", ease):
                raise RuntimeError(f"pre step {i + 1}: bad transition name or ease")
            dur = number(s.get("dur"), "dur", 0.2, 3, 0.8)
            shift = duration_of(a) - dur  # where b starts in the joined clip
            r = run([PY, "gl_join.py", a, b, target, "--name", name, "--dur", dur, "--ease", ease], cwd="scripts")
            moments[out] = moments.get(a.name, []) + [shift + dur / 2] + [shift + t for t in moments.get(b.name, [])]
        else:
            html = s.get("html")
            if not isinstance(html, str) or not 20 <= len(html) <= 20000:
                raise RuntimeError(f"pre step {i + 1}: html must be a text of 20 to 20000 characters")
            if "__WORDS__" in html:
                wf = need(media_name(s.get("words"), "words", ".json"))
                html = html.replace("__WORDS__", wf.read_text(encoding="utf-8").replace("</", "<\\/"))
            Path(f"{tmp}.html").write_text(html, encoding="utf-8")
            r = run([PY, "scripts/overlay_render.py", f"{tmp}.html", target, "--size", size_arg(s.get("size"), preview), "--fps", "30"])
        log.append(f"pre {i + 1} {kind}: {last_line(r) or out}")
    return log


def do_render(payload):
    plan = payload.get("plan")
    if not isinstance(plan, dict):
        raise RuntimeError("payload.plan must be an object")
    preview = bool(payload.get("preview", True))
    name = re.sub(r"[^A-Za-z0-9_-]", "", str(payload.get("name", "edit")))[:40] or "edit"
    kind = "preview" if preview else "final"
    (OUT / "render").mkdir(parents=True, exist_ok=True)
    moments = {}
    pre_log = run_pre(payload.get("pre"), preview, moments)
    plan_file, mp4 = OUT / "plan.json", OUT / "render" / f"{name}-{kind}.mp4"
    plan_file.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
    log = run([PY, "scripts/edit_run.py", plan_file, MEDIA, mp4, *moment_args(moments, OUT / "plan")] + (["--preview"] if preview else [])).stdout
    at = ",".join(str(t) for t in json.loads((OUT / "plan-moments.json").read_text(encoding="utf-8")))
    log = "\n".join(pre_log + [log])
    run([PY, "scripts/media_probe.py", *(["--at", at] if at else []), OUT / "probe", mp4])
    (OUT / "render" / "log.txt").write_text(log, encoding="utf-8")
    return [stash(mp4, mp4.name), stash(OUT / "render" / "log.txt", f"{name}-{kind}-log.txt"),
            stash(OUT / "probe" / "summary.txt", f"{name}-{kind}-summary.txt")] + \
        [stash(f, f"{name}-{kind}-frames.jpg") for f in (OUT / "probe").glob("*_frames.jpg")]


def main():
    status, files = {"job_id": JOB_ID, "mode": MODE, "media_id": MEDIA_ID, "ok": False}, []
    UP.mkdir(parents=True, exist_ok=True)
    try:
        if not re.fullmatch(r"[a-f0-9]{32}", JOB_ID) or not re.fullmatch(r"media-[0-9a-z-]{4,40}", MEDIA_ID):
            raise RuntimeError("bad job id or media id")
        payload = json.loads(os.environ.get("PAYLOAD") or "{}")
        if MODE not in ("import", "share"):
            run([PY, "scripts/media_fetch.py", "get", MEDIA_ID, MEDIA])
        if MODE == "import":
            files = do_import(payload)
        elif MODE == "share":
            files = do_share(payload)
        elif MODE == "probe":
            files = do_probe()
        elif MODE == "transcribe":
            files = do_transcribe(payload)
        elif MODE == "render":
            files = do_render(payload)
        else:
            raise RuntimeError(f"unknown mode {MODE!r}")
        status["ok"] = True
    except (Exception, SystemExit) as error:
        status["error"] = str(error)[:400]
    status["files"] = [f.name.split(f"result-{JOB_ID}-", 1)[-1] for f in files]
    status_file = UP / f"result-{JOB_ID}-status.json"
    status_file.write_text(json.dumps(status, ensure_ascii=False), encoding="utf-8")
    try:
        run([PY, "scripts/media_fetch.py", "put", MEDIA_ID, *files, status_file])
    except RuntimeError as error:
        sys.exit(f"could not store the results: {error}")
    print(f"edit job {MODE}: {'ok' if status['ok'] else 'failed'}, {len(files)} result files stored in the private draft")
    if not status["ok"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
