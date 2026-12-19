"""Ear probe (engine-sounds tasks 2-3): speak ONE sentence in several emotions with edge-tts, then measure each line
before the mix (raw) and inside the real mix (render_html.mux), so we can see what the mix does to the styles.

Run in the render image from the repo root:  python3 scripts/ear_probe.py OUTDIR [voice]
Writes OUTDIR/probe.json and prints a table. Needs edge-tts (pip install edge-tts), ffmpeg, numpy, playwright (image).
Numbers only: it says nothing about taste. Few takes, one sentence: UNSURE for general claims.
"""
import asyncio
import json
import pathlib
import subprocess
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import render_html as rh  # noqa: E402
import voice_edge as ve  # noqa: E402
import voice_measures as vm  # noqa: E402

SENTENCE = "I did not expect to see you here today."
STYLES = ["neutral", "happy", "sad", "angry", "whisper", "scared", "tired", "serious"]
GAP = 5.0


def decode(path, start=None, length=None):
    cmd = ["ffmpeg", "-loglevel", "error"]
    if start is not None:
        cmd += ["-ss", f"{start:.3f}", "-t", f"{length:.3f}"]
    cmd += ["-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(vm.SR), "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, dtype=np.float32)


def stats(samples):
    """Loudness while speaking (mean RMS dB of frames above the pause level), peak dB, median pitch."""
    if samples.size == 0:
        return {"level_db": None, "peak_db": None, "pitch_hz": None}
    levels = np.array([vm.rms_db(samples[i:i + vm.HOP]) for i in range(0, max(len(samples) - vm.HOP + 1, 0), vm.HOP)])
    on = levels[levels > -45]
    m = vm.measure(samples)
    return {"level_db": round(float(on.mean()), 1) if on.size else None,
            "peak_db": round(float(20 * np.log10(max(float(np.abs(samples).max()), 1e-6))), 1),
            "pitch_hz": (m["pitch"] or {}).get("median_hz")}


def main():
    out = pathlib.Path(sys.argv[1])
    voice = sys.argv[2] if len(sys.argv) > 2 else "en-US-GuyNeural"
    out.mkdir(parents=True, exist_ok=True)
    rh.OUT = out
    clips, rows = [], []
    for i, style in enumerate(STYLES):
        line = {"text": SENTENCE}
        if style != "neutral":
            line["style"] = style
        v, rate, pitch, volume = ve.edge_settings(line, voice, 0)
        path = out / f"probe{i}.mp3"
        words = asyncio.run(rh.tts(SENTENCE, v, rate, path, pitch, volume))
        length = rh.probe(path)
        start = 0.5 + i * GAP
        clips.append((path, start, 1.0))
        rows.append({"style": style, "edge": [rate, pitch, volume], "start": start, "length": round(length, 2),
                     "raw": stats(decode(path))})
    total = 0.5 + len(STYLES) * GAP + 1
    silent = out / "probe_silent.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c=black:s=160x90:r=10:d={total}",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(silent)], check=True)
    final = out / "probe_mix.mp4"
    rh.mux(silent, final, total, clips, None, 0.35, None)
    for r in rows:
        r["mixed"] = stats(decode(final, r["start"], r["length"]))
    base = next(r for r in rows if r["style"] == "neutral")
    for r in rows:
        for k in ("raw", "mixed"):
            a, b = r[k]["level_db"], base[k]["level_db"]
            r[k]["vs_neutral_db"] = round(a - b, 1) if a is not None and b is not None else None
    (out / "probe.json").write_text(json.dumps(rows, indent=1))
    print(f"{'style':8} {'edge r/p/v':13} {'raw dB':>7} {'vsN':>5} {'mix dB':>7} {'vsN':>5} {'raw Hz':>7} {'mix Hz':>7}")
    for r in rows:
        print(f"{r['style']:8} {str(r['edge']):13} {r['raw']['level_db']!s:>7} {r['raw']['vs_neutral_db']!s:>5} "
              f"{r['mixed']['level_db']!s:>7} {r['mixed']['vs_neutral_db']!s:>5} {r['raw']['pitch_hz']!s:>7} {r['mixed']['pitch_hz']!s:>7}")


if __name__ == "__main__":
    main()
