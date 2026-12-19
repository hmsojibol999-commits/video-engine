"""Second opinion transcript (task 6): wav2vec2 CTC, a different model family from Whisper. Free, CPU.

It hears sounds, not language, so it does not 'fix' a missing or wrong word the way Whisper's language model can.
Same JSON shape as transcribe_fallback.py but without word confidence.
Usage: python scripts/transcribe_check.py <media> <out.json> [--start S --end E]
Needs: pip install torch transformers (CPU).
"""
import argparse
import json
import subprocess
from pathlib import Path

MODEL = "facebook/wav2vec2-base-960h"


def load_audio(path, start=None, end=None):
    import numpy as np
    cmd = ["ffmpeg", "-v", "error"]
    if start is not None:
        cmd += ["-ss", str(start)]
    if end is not None:
        cmd += ["-t", str(end - (start or 0))]
    cmd += ["-i", str(path), "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, check=True, capture_output=True).stdout, np.float32)


def transcribe(path, start=None, end=None, window=30.0):
    import torch
    from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor
    proc = Wav2Vec2Processor.from_pretrained(MODEL)
    model = Wav2Vec2ForCTC.from_pretrained(MODEL).eval()
    audio = load_audio(path, start, end)
    offset = float(start or 0)
    step = int(window * 16000)
    words = []
    for pos in range(0, len(audio), step):
        piece = audio[pos:pos + step]
        if len(piece) < 1600:
            continue
        inputs = proc(piece, sampling_rate=16000, return_tensors="pt")
        with torch.no_grad():
            logits = model(inputs.input_values).logits
        ids = torch.argmax(logits, dim=-1)
        out = proc.decode(ids[0], output_word_offsets=True)
        seconds_per_frame = len(piece) / 16000 / logits.shape[1]
        for w in out.word_offsets:
            words.append({"text": w["word"].lower(),
                          "start": round(offset + pos / 16000 + w["start_offset"] * seconds_per_frame, 2),
                          "end": round(offset + pos / 16000 + w["end_offset"] * seconds_per_frame, 2)})
    return {"source": "wav2vec2", "model": MODEL, "words": words, "segments": []}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("out")
    ap.add_argument("--start", type=float)
    ap.add_argument("--end", type=float)
    a = ap.parse_args()
    r = transcribe(a.file, a.start, a.end)
    Path(a.out).write_text(json.dumps(r, indent=1))
    print(f"{r['source']}: {len(r['words'])} words")
    print(" ".join(w["text"] for w in r["words"]))
