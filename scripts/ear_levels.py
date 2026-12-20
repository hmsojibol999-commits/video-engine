"""Ear check (engine-sounds task 3): per-line level, pitch, pace, and short-term loudness (LUFS) jumps.

CLI:  python3 scripts/ear_levels.py AUDIO lines.json      lines.json = [{"start": s, "length": s, "text": "..."}]
level_db is mean RMS of speaking frames (dBFS), NOT LUFS. Jumps use ffmpeg ebur128 short-term (3 s window).
The jump limit is a first guess, not judged by ear.
"""
import json
import pathlib
import re
import subprocess
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import voice_measures as vm  # noqa: E402

PAUSE_DB = -45
WINDOW = 3.0
JUMP_LU = 6.0
AUDIBLE = -40.0


def decode(path, start=None, length=None):
    cmd = ["ffmpeg", "-loglevel", "error"]
    if start is not None:
        cmd += ["-ss", f"{start:.3f}", "-t", f"{length:.3f}"]
    cmd += ["-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(vm.SR), "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, dtype=np.float32)


def stats(samples, text=""):
    frames = range(0, max(len(samples) - vm.HOP + 1, 0), vm.HOP)
    levels = np.array([vm.rms_db(samples[i:i + vm.HOP]) for i in frames])
    on = levels[levels > PAUSE_DB]
    if on.size == 0:
        return {"level_db": None, "pitch_hz": None, "words_per_s": None}
    speaking = on.size * vm.HOP / vm.SR
    pitch = (vm.measure(samples)["pitch"] or {}).get("median_hz")
    return {"level_db": round(float(on.mean()), 1), "pitch_hz": pitch,
            "words_per_s": round(len(text.split()) / speaking, 2) if text else None}


def short_term(path):
    """(time, LUFS) pairs from ffmpeg ebur128."""
    run = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128", "-f", "null", "-"],
                         capture_output=True, text=True, check=True)
    return [(float(t), float(s)) for t, s in re.findall(r"t:\s*([\d.]+).*?S:\s*(-?[\d.]+)", run.stderr)]


def jumps(series, limit=JUMP_LU):
    """Compare each 3 s window with the one right before it; keep the biggest change of each group."""
    found, j = [], 0
    for t, s in series:
        while series[j][0] < t - WINDOW:
            j += 1
        before_t, before = series[j]
        change = s - before
        if before_t < WINDOW or t - before_t < WINDOW - 0.2 or min(s, before) < AUDIBLE or abs(change) < limit:
            continue
        item = {"at": round(t - WINDOW, 1), "change_lu": round(change, 1)}
        if found and t - found[-1]["last"] < 1.0:
            if abs(change) > abs(found[-1]["change_lu"]):
                found[-1].update(item)
            found[-1]["last"] = t
        else:
            found.append({**item, "last": t})
    return [{k: v for k, v in f.items() if k != "last"} for f in found]


def report(path, lines):
    rows = [{**x, **stats(decode(path, x["start"], x["length"]), x.get("text", ""))} for x in lines]
    return {"lines": rows, "jumps": jumps(short_term(path))}


if __name__ == "__main__":
    print(json.dumps(report(sys.argv[1], json.loads(pathlib.Path(sys.argv[2]).read_text())), indent=1))
