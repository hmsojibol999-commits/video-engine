"""Task 6 calibration: same narrator, neutral vs emotional takes, measured with voice_measures (heavy: Chatterbox + edge-tts).
Run: python scripts/test_flatness_live.py   -> RESULT lines.
"""
import asyncio
import pathlib
import subprocess
import sys
import wave

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import voice_chatterbox as cb
import voice_edge as ve
import voice_measures as vm

out = pathlib.Path("/tmp/flat")
out.mkdir(exist_ok=True)
EN = [("The house was quiet that night.", "serious"), ("Then she heard a small sound at the door.", "scared"),
      ("It was only the old cat, home at last!", "happy"), ("She sat down and cried from relief.", "sad"),
      ("Tomorrow, everything will be better.", "tender"), ("Now go and win this thing!", "excited")]
BN = [("আজ আমার খুব আনন্দের দিন।", "happy"), ("কিন্তু সবাই আমাকে ছেড়ে চলে গেছে।", "sad"),
      ("শুনলে কেউ জানলে বিপদ হবে।", "whisper"), ("আমরা জিতে গেছি!", "excited"),
      ("আর পারছি না, আমি অনেক ক্লান্ত।", "tired")]


def to16(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", "16000", "-"], capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768


def report(name, parts):
    gap = np.zeros(int(0.5 * vm.SR), dtype=np.float32)
    mix = np.concatenate([np.concatenate([p, gap]) for p in parts])
    m = vm.measure(mix)
    print(f"RESULT {name}: pitch={m['pitch']} variety={m['variety']}", flush=True)
    print(vm.text_of(m).replace("\n", " | "), flush=True)


for label, style in (("chatterbox neutral", lambda e: "example"), ("chatterbox emotional", lambda e: e)):
    jobs = [(t, style(e), 0, str(out / f"c{label[-3:]}{i}.wav")) for i, (t, e) in enumerate(EN)]
    cb.synthesize(jobs)
    report(label, [to16(j[3]) for j in jobs])

import edge_tts


async def edge(label, use):
    parts = []
    for i, (t, e) in enumerate(BN):
        v, r, p, vol = ve.edge_settings({"style": e} if use else {}, "bn-BD-NabanitaNeural", 0)
        path = str(out / f"e{label}{i}.mp3")
        await edge_tts.Communicate(t, v, rate=f"{r:+d}%", pitch=f"{p:+d}Hz", volume=f"{vol:+d}%").save(path)
        parts.append(to16(path))
    report(f"edge bangla {label}", parts)


asyncio.run(edge("neutral", False))
asyncio.run(edge("emotional", True))
print("RESULT done", flush=True)
