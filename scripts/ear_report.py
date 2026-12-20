"""Ear report (engine-final task 11): one run, every ear check, each with its MEASURED accuracy and an UNSURE label.

CLI:  python3 scripts/ear_report.py AUDIO lines.json [--sfx STEM.wav cues.json] [--models]
  lines.json = [{"start": s, "length": s, "text": "...", "style": "sad"}]   (style is optional: what the line should feel like)
  default      : level, pitch, pace, short-term loudness jumps (+ sfx onsets with --sfx). Needs ffmpeg + numpy only.
  --models     : also emotion (emotion2vec+ base) and naturalness (UTMOS22). Needs torch + funasr, a few minutes on CPU.
A check is UNSURE when its measured rate is below 0.9, the sample is under 30, or it was never checked on this kind of voice.
Sources of the numbers: ENGINE_SOUNDS_LOG.md (tasks 3, 4, 5, 10).
"""
import json
import pathlib
import subprocess
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))

UNSURE_BELOW = 0.9
MIN_SAMPLE = 30
SR16 = 16000
# name -> (measured rate or None, sample size, what it was measured on / cannot say)
CHECKS = {
    "level": (None, 0, "tested on tones of known level only; not judged by ear"),
    "pitch": (None, 0, "median of frame pitch; accuracy not measured"),
    "pace": (None, 0, "words per second of speaking frames; accuracy not measured"),
    "jumps": (None, 0, "limit 6 LU is a guess; not heard by ear"),
    "sfx onset": (1.0, 13, "built-in effects, effects-only stem; music timing not checked"),
    "emotion": (0.931, 216, "acted RAVDESS; edge TTS read 18/18 neutral, Chatterbox 26/27 neutral: TTS accuracy NOT verified"),
    "naturalness": (1.0, 18, "clean beat 4 damage kinds 18/18; edge voice only; cannot judge emotion or words"),
}
TTS_UNVERIFIED = {"emotion"}


def verdict(name):
    """'rate n=..' plus UNSURE when the check is not proven for our voices."""
    rate, n, note = CHECKS[name]
    unsure = rate is None or rate < UNSURE_BELOW or n < MIN_SAMPLE or name in TTS_UNVERIFIED
    head = "accuracy not measured" if rate is None else f"measured {rate:.2f} (n={n})"
    return f"{name}: {head}{' UNSURE' if unsure else ''} - {note}"


def cut16(path, start, length):
    cmd = ["ffmpeg", "-loglevel", "error", "-ss", f"{start:.3f}", "-t", f"{length:.3f}", "-i", str(path),
           "-f", "f32le", "-ac", "1", "-ar", str(SR16), "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, dtype=np.float32).copy()


def model_rows(path, lines):
    """Emotion label and MOS per line. Heavy: torch + funasr."""
    import torch
    from funasr import AutoModel
    import ear_emotion
    import ear_naturalness
    emo = AutoModel(model="emotion2vec/emotion2vec_plus_base", hub="hf", disable_update=True)
    mos = ear_naturalness.load_model()
    rows = []
    for x in lines:
        wave = cut16(path, x["start"], x["length"])
        heard = ear_emotion.top(emo.generate(wave, granularity="utterance", extract_embedding=False)[0])
        with torch.no_grad():
            score = float(mos(torch.from_numpy(wave).unsqueeze(0), SR16)[0])
        rows.append({"emotion": heard, "mos": round(score, 2)})
    return rows


def render(levels, onsets=None, models=None):
    """Text report from plain data (testable without audio)."""
    out = []
    for i, row in enumerate(levels["lines"]):
        extra = models[i] if models else {}
        asked = f" asked={row['style']}" if row.get("style") else ""
        out.append(f"line {i}: level {row.get('level_db')} dB  pitch {row.get('pitch_hz')} Hz  pace {row.get('words_per_s')} w/s"
                   + asked + (f"  heard={extra['emotion']}  MOS {extra['mos']}" if extra else ""))
    jumps = levels.get("jumps") or []
    out.append("loudness jumps: " + (", ".join(f"{j['at']}s {j['change_lu']:+} LU" for j in jumps) if jumps else "none"))
    if onsets:
        out.append("sfx onsets: " + ", ".join(f"{r['name']}@{r['at']}s onset {r['onset_delay']} peak {r['peak_delay']}" for r in onsets))
    used = ["level", "pitch", "pace", "jumps"] + (["sfx onset"] if onsets else []) + (["emotion", "naturalness"] if models else [])
    out.append("how far to trust:")
    out += ["  " + verdict(name) for name in used]
    return "\n".join(out)


def run(path, lines, models=False):
    """Text report for the analyze_media ear option: levels, pitch, pace, jumps; emotion + naturalness only with models=True."""
    import ear_levels
    levels = ear_levels.report(path, lines)
    for row, src in zip(levels["lines"], lines):
        if src.get("style"):
            row["style"] = src["style"]
    return render(levels, None, model_rows(path, lines) if models else None)


def main():
    import ear_levels
    import ear_onsets
    args = sys.argv[1:]
    lines = json.loads(pathlib.Path(args[1]).read_text())
    levels = ear_levels.report(args[0], lines)
    for row, src in zip(levels["lines"], lines):
        if src.get("style"):
            row["style"] = src["style"]
    onsets = None
    if "--sfx" in args:
        i = args.index("--sfx")
        cues = json.loads(pathlib.Path(args[i + 2]).read_text())
        onsets = ear_onsets.at_cues(ear_levels.decode(args[i + 1]), ear_levels.vm.SR, cues)
    models = model_rows(args[0], lines) if "--models" in args else None
    print(render(levels, onsets, models))


if __name__ == "__main__":
    main()
