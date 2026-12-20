"""Ear test set (engine-sounds task 2): speak a few sentences in each style with edge-tts and write labels.json.

Run in the render image from the repo root:  python3 scripts/ear_testset.py OUTDIR [voice]
The label is the STYLE WE ASKED FOR (rate, pitch, volume settings), not a human-judged emotion. Good for level,
pitch and pace checks. NOT ground truth for an emotion model: that needs a human-labelled public set.
Chatterbox lines are not in this set yet.
"""
import asyncio
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import render_html as rh  # noqa: E402
import voice_edge as ve  # noqa: E402

SENTENCES = [
    "I did not expect to see you here today.",
    "The train leaves the station at seven.",
    "Please close the door before you go.",
]
STYLES = ["neutral", "happy", "sad", "angry", "whisper", "scared"]


def main():
    out = pathlib.Path(sys.argv[1])
    voice = sys.argv[2] if len(sys.argv) > 2 else "en-US-GuyNeural"
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for s, text in enumerate(SENTENCES):
        for style in STYLES:
            line = {"text": text}
            if style != "neutral":
                line["style"] = style
            v, rate, pitch, volume = ve.edge_settings(line, voice, 0)
            name = f"s{s}_{style}.mp3"
            asyncio.run(rh.tts(text, v, rate, out / name, pitch, volume))
            rows.append({"file": name, "sentence": s, "style": style, "voice": v, "edge": [rate, pitch, volume]})
    (out / "labels.json").write_text(json.dumps(rows, indent=1))
    print(f"{len(rows)} lines written to {out}")


if __name__ == "__main__":
    main()
