#!/usr/bin/env python3
"""Transcript with word times (project video-editor-engine, task 4). Runs in the render image + faster-whisper.

Usage: media_transcribe.py FILE OUTDIR [--lang auto|en|bn|...] [--model small]
Writes OUTDIR/transcript.json (language, segments, words with start/end) and OUTDIR/transcript.txt
(short lines '[start-end] text' for Claude). Setup in the container: pip install faster-whisper.
Bangla and other non-English speech: use --lang auto or the language code; quality depends on the model
and is checked per test (see CAPABILITIES.md). Words with low confidence are marked '?' in the text file.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path


# Bangla finding (test 2026-12-13, synthetic Bangla speech, CPU int8): without a prompt small and medium write Bangla
# in Devanagari letters, phonetically close, with good word times. A Bangla prompt made 'small' hallucinate and
# 'medium' only partly right. So: use the times, let Claude rewrite the text into Bangla script, do not trust it blindly.


def load_audio(path):
    """16 kHz mono float samples decoded by ffmpeg (faster-whisper's own decoder failed in the render image: av version clash)."""
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("outdir")
    ap.add_argument("--lang", default="auto")
    ap.add_argument("--model", default="small")
    ap.add_argument("--prompt", default="", help="text that sets the script/style, e.g. a Bangla sentence")
    args = ap.parse_args()
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("faster-whisper is not installed (pip install faster-whisper)")
    out = Path(args.outdir)
    out.mkdir(parents=True, exist_ok=True)
    model = WhisperModel(args.model, device="cpu", compute_type="int8")
    prompt = args.prompt
    segments, info = model.transcribe(load_audio(args.file), language=None if args.lang == "auto" else args.lang,
                                      initial_prompt=prompt or None,
                                      word_timestamps=True, vad_filter=True, condition_on_previous_text=False)
    result = {"model": args.model, "language": info.language, "language_probability": round(info.language_probability, 3),
              "duration": round(info.duration, 2), "segments": []}
    lines = []
    for seg in segments:
        words = [{"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2), "p": round(w.probability, 2)} for w in (seg.words or [])]
        result["segments"].append({"s": round(seg.start, 2), "e": round(seg.end, 2), "text": seg.text.strip(), "words": words})
        marked = " ".join(w["w"] + ("?" if w["p"] < 0.5 else "") for w in words) or seg.text.strip()
        lines.append(f"[{seg.start:.1f}-{seg.end:.1f}] {marked}")
    (out / "transcript.json").write_text(json.dumps(result, ensure_ascii=False))
    head = f"language {result['language']} ({result['language_probability']}), model {args.model}, {result['duration']}s, {len(lines)} segments"
    text = head + "\n" + ("\n".join(lines) if lines else "no speech found")
    (out / "transcript.txt").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
