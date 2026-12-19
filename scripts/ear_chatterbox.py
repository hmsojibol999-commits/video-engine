"""Ear test set for Chatterbox (engine-sounds task 11, step 1): same sentences as ear_testset.py.

Setup:  pip install chatterbox-tts==0.1.7 faster-whisper "setuptools<81"   (needs ffmpeg)
CLI:    python3 scripts/ear_chatterbox.py OUTDIR
Writes wavs + labels.json (read by ear_emotion.py) and prints the engine's notes. CPU: slow.
'x:1.5' is the same emotion at higher intensity.
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import ear_testset  # noqa: E402
import voice_chatterbox as vc  # noqa: E402

ROLES = ["example", "happy", "sad", "angry", "scared", "whisper", "happy:1.5", "sad:1.5", "angry:1.5"]


def main():
    out = pathlib.Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    jobs, rows = [], []
    for s, text in enumerate(ear_testset.SENTENCES):
        for role in ROLES:
            name = f"s{s}_{role.replace(':', '_')}.wav"
            jobs.append((text, role, 0, str(out / name)))
            rows.append({"file": name, "sentence": s, "style": role})
    _, notes = vc.synthesize(jobs)
    (out / "labels.json").write_text(json.dumps(rows, indent=1))
    print("\n".join(notes))
    print(f"{len(rows)} lines written to {out}")


if __name__ == "__main__":
    main()
