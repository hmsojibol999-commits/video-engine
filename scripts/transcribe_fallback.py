"""Fallback transcript (task 5): faster-whisper on the runner, free, no GPU.

Same JSON shape as src/transcript.ts: {source, model, words:[{text,start,end}], segments:[{start,end,avgLogprob,noSpeechProb}]}.
Usage: python scripts/transcribe_fallback.py <media file> <out.json> [--model small.en] [--start S --end E]
Needs: pip install faster-whisper (the render image has ffmpeg).
"""
import argparse
import json
import subprocess
from pathlib import Path


def load_audio(path, start=None, end=None):
    """16 kHz mono float32 samples made by ffmpeg. faster-whisper then needs no PyAV: the render image's PyAV is too old for it."""
    import numpy as np
    cmd = ["ffmpeg", "-v", "error"]
    if start is not None:
        cmd += ["-ss", str(start)]
    if end is not None:
        cmd += ["-t", str(end - (start or 0))]
    cmd += ["-i", str(path), "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"]
    raw = subprocess.run(cmd, check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.float32)


def transcribe(path, model_name="small.en", start=None, end=None):
    from faster_whisper import WhisperModel
    audio = load_audio(path, start, end)
    offset = float(start or 0)
    model = WhisperModel(model_name, device="cpu", compute_type="int8")
    # no VAD filter: it could hide speech, and a hidden word would look like a missing word
    segs, info = model.transcribe(audio, language="en", word_timestamps=True, vad_filter=False, condition_on_previous_text=False)
    words, segments = [], []
    for seg in segs:
        segments.append({"start": round(seg.start + offset, 2), "end": round(seg.end + offset, 2),
                         "avgLogprob": round(seg.avg_logprob, 3), "noSpeechProb": round(seg.no_speech_prob, 3)})
        for w in seg.words or []:
            text = w.word.strip()
            if text:
                words.append({"text": text, "start": round(w.start + offset, 2), "end": round(w.end + offset, 2),
                              "prob": round(w.probability, 3)})
    return {"source": "faster-whisper", "model": model_name, "words": words, "segments": segments}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("out")
    ap.add_argument("--model", default="small.en")
    ap.add_argument("--start", type=float)
    ap.add_argument("--end", type=float)
    a = ap.parse_args()
    result = transcribe(a.file, a.model, a.start, a.end)
    Path(a.out).write_text(json.dumps(result, indent=1))
    print(f"{result['source']} {result['model']}: {len(result['words'])} words, {len(result['segments'])} segments")
    print(" ".join(w["text"] for w in result["words"]))
