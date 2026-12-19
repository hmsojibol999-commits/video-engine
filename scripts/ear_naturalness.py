"""Ear check (engine-final task 10): naturalness score (MOS) of a voice line with UTMOS22 strong, and does it rank right?

Setup:  pip install torch torchaudio numpy (CPU); the model comes from torch.hub tarepan/SpeechMOS:v1.2.0.
Licence: SpeechMOS and UTMOS22 weights are MIT (model cards of SpeechMOS, TigreGotico/utmos-onnx, vokra/utmos22-strong).
CLI:    python3 scripts/ear_naturalness.py SETDIR      SETDIR = output of ear_testset.py (labels.json + mp3)
For every clean line it makes damaged copies (clipped, noisy, muffled, pitch+speed shifted) in numpy and counts how
often the clean copy scores higher. A rate below 0.9 is printed as UNSURE. MOS says 'sounds like clean natural speech',
it does NOT say if the emotion fits or if the words are right.
"""
import json
import pathlib
import subprocess
import sys

import numpy as np

SR = 16000
SEED = 7
UNSURE_BELOW = 0.9


def decode(path):
    cmd = ["ffmpeg", "-loglevel", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, dtype=np.float32).copy()


def damage(wave, kind, seed=SEED):
    """One damaged copy of a mono float wave. Deterministic."""
    wave = np.asarray(wave, dtype=np.float32)
    if kind == "clip":  # heavy gain, then hard clip
        return np.clip(wave * 12.0, -1.0, 1.0).astype(np.float32)
    if kind == "noise":  # white noise at about 5 dB signal-to-noise
        rng = np.random.default_rng(seed)
        power = float(np.mean(wave ** 2)) or 1e-9
        noise = rng.standard_normal(len(wave)).astype(np.float32) * np.sqrt(power / 10 ** 0.5)
        return np.clip(wave + noise, -1.0, 1.0).astype(np.float32)
    if kind == "muffled":  # 12-tap moving average = low-pass near 1.3 kHz
        return np.convolve(wave, np.ones(12, dtype=np.float32) / 12, mode="same").astype(np.float32)
    if kind == "pitch":  # play 1.4x faster: pitch and speed both wrong
        idx = np.arange(0, len(wave) - 1, 1.4)
        return np.interp(idx, np.arange(len(wave)), wave).astype(np.float32)
    raise ValueError(f"unknown damage {kind}")


KINDS = ["clip", "noise", "muffled", "pitch"]


def pair_accuracy(clean, damaged):
    """Share of pairs where the clean score is higher than its damaged copy (ties count as wrong)."""
    if len(clean) != len(damaged) or not clean:
        raise ValueError("need two lists of the same non-zero length")
    return sum(c > d for c, d in zip(clean, damaged)) / len(clean)


def label(rate):
    return f"{rate:.2f}" + (" UNSURE" if rate < UNSURE_BELOW else "")


def load_model():
    import torch
    # skip_validation: torch.hub asks the GitHub API about forks first; from a shared runner that call is often rate limited
    return torch.hub.load("tarepan/SpeechMOS:v1.2.0", "utmos22_strong", trust_repo=True, skip_validation=True)


def main():
    import torch
    folder = pathlib.Path(sys.argv[1])
    rows = json.loads((folder / "labels.json").read_text())
    model = load_model()

    def score(wave):
        with torch.no_grad():
            return float(model(torch.from_numpy(wave).unsqueeze(0), SR)[0])

    clean, by_style, damaged = [], {}, {k: [] for k in KINDS}
    for row in rows:
        wave = decode(folder / row["file"])
        mos = score(wave)
        clean.append(mos)
        by_style.setdefault(row["style"], []).append(mos)
        for kind in KINDS:
            damaged[kind].append(score(damage(wave, kind)))
    print(f"lines={len(rows)} clean mean MOS={np.mean(clean):.2f} min={min(clean):.2f} max={max(clean):.2f}")
    for style, vals in by_style.items():
        print(f"  style {style:8} mean MOS {np.mean(vals):.2f}")
    for kind in KINDS:
        gap = float(np.mean(clean) - np.mean(damaged[kind]))
        print(f"  clean > {kind:8} rate {label(pair_accuracy(clean, damaged[kind]))}  mean MOS {np.mean(damaged[kind]):.2f}  gap {gap:+.2f}")
    print("  cannot say: emotion fit, right words, accent. Measured only on edge-tts lines + numpy damage.")


if __name__ == "__main__":
    main()
