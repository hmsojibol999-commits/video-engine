"""Extra release-note lines for a finished render. Both are OFF unless an env flag is 1 (never blocks a release).

REPORT_V2=1   -> 'engine <sha>' and 'html <ref>' lines (which engine and which HTML made this video).
MEDIA_CHECK=1 -> one 'CHECK' line: video+audio streams, length near the expected one, sound not silent.
Needs only the standard library; the check calls ffprobe/ffmpeg and turns any failure into a warning line.
"""
import hashlib
import json
import os
import re
import subprocess

LENGTH_TOLERANCE = 0.6  # seconds between the file and the planned length
SILENT_DB = -50.0  # mean volume under this = silent


def flag_on(name, env=None):
    return (env if env is not None else os.environ).get(name, "").strip() == "1"


def html_ref(payload, html):
    """A repo: test payload names its file; any other payload is identified by a short hash of the HTML."""
    if payload and payload.startswith("repo:"):
        return payload[5:].strip()[:120]
    digest = hashlib.sha256((html or "").encode("utf-8")).hexdigest()[:12]
    return f"inline sha256:{digest} ({len(html or '')} chars)"


def engine_lines(env, payload, html):
    sha = (env.get("GITHUB_SHA") or "").strip()
    ref = (env.get("GITHUB_REF_NAME") or "").strip()
    engine = f"{sha[:7]} ({ref})" if sha and ref else (sha[:7] or "unknown")
    return [f"engine {engine}", f"html {html_ref(payload, html)}"]


def judge(probe, mean_db, expected):
    """probe = ffprobe -of json dict; mean_db = mean volume in dB or None; expected = planned seconds or None."""
    streams = {s.get("codec_type") for s in probe.get("streams", [])}
    try:
        length = float(probe.get("format", {}).get("duration"))
    except (TypeError, ValueError):
        length = 0.0
    problems = []
    if "video" not in streams:
        problems.append("no video stream")
    if "audio" not in streams:
        problems.append("no audio stream")
    if length <= 0:
        problems.append("length unknown")
    elif expected and abs(length - expected) > LENGTH_TOLERANCE:
        problems.append(f"length {length:.2f}s vs planned {expected:.2f}s")
    if "audio" in streams and mean_db is not None and mean_db < SILENT_DB:
        problems.append(f"sound almost silent ({mean_db:.1f} dB)")
    if problems:
        return "CHECK WARN: " + "; ".join(problems)
    heard = f", mean {mean_db:.1f} dB" if mean_db is not None else ""
    return f"CHECK OK: video+audio, {length:.2f}s{heard}"


def media_check(path, expected=None, run=subprocess.run):
    try:
        probe = run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type:format=duration", "-of", "json",
                     str(path)], capture_output=True, text=True, timeout=120)
        data = json.loads(probe.stdout or "{}")
        vol = run(["ffmpeg", "-nostats", "-i", str(path), "-vn", "-af", "volumedetect", "-f", "null", "-"],
                  capture_output=True, text=True, timeout=300)
        found = re.search(r"mean_volume:\s*(-?[\d.]+) dB", vol.stderr or "")
        return judge(data, float(found.group(1)) if found else None, expected)
    except Exception as error:  # a broken check must never stop a release
        return f"CHECK WARN: could not run ({str(error)[:80]})"


def extra_lines(video, expected, payload, html, env=None):
    """Lines to append to report.txt. Empty text when both flags are off."""
    env = env if env is not None else os.environ
    lines = []
    if flag_on("REPORT_V2", env):
        lines += engine_lines(env, payload, html)
    if flag_on("MEDIA_CHECK", env):
        lines.append(media_check(video, expected))
    return "\n".join(lines)
