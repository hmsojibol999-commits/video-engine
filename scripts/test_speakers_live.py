"""Live test of speakers + emotions with the real Chatterbox model (heavy; needs the voice stack and ffmpeg).
Run: python scripts/test_speakers_live.py OUTDIR   -> prints RESULT lines (target vs measured pitch, length).
"""
import pathlib
import sys
import wave

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import voice_chatterbox as cb

out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/spk")
out.mkdir(parents=True, exist_ok=True)
LINES = [
    ("I really missed you today.", "tender@woman"),
    ("Why did you leave me alone?", "sad@boy"),
    ("Come here and sit with me.", "calm@old_man"),
    ("We did it, we won the game!", "excited@girl"),
    ("Stop. Do not touch that.", "angry@man"),
    ("I am so tired of waiting.", "tired"),
]
jobs = [(t, r, 0, str(out / f"l{i}.wav")) for i, (t, r) in enumerate(LINES)]
words, notes = cb.synthesize(jobs)
for i, (t, r, _, p) in enumerate(jobs):
    with wave.open(p) as w:
        rate, n = w.getframerate(), w.getnframes()
        x = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32) / 32768
    f0 = cb.estimate_pitch(x, rate)
    _, sp = cb.split_role(r)
    target = cb.SPEAKERS[sp][0] if sp else None
    print(f"RESULT line {i} role={r} target={target} got={None if f0 is None else round(f0)} len={n / rate:.2f}s words={len(words[i] or [])}", flush=True)
for n in notes:
    print("NOTE", n, flush=True)
print("RESULT done", flush=True)
