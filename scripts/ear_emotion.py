"""Ear check (engine-sounds task 5): emotion of a voice line with emotion2vec+ base, and how often it is right.

Setup:  pip install funasr torch torchaudio huggingface_hub (CPU)
CLI:    python3 scripts/ear_emotion.py RAVDESS_DIR [EDGE_SET_DIR]
Model licence: FunASR model licence (attribution). RAVDESS is CC BY-NC-SA 4.0: used only to measure, never
shipped. RAVDESS is acted English; accuracy there does NOT prove accuracy on TTS or Bangla voices.
"""
import collections
import json
import pathlib
import sys

RAVDESS = {"01": "neutral", "03": "happy", "04": "sad", "05": "angry", "06": "fearful"}


def top(result, allowed=None):
    """Best label of one funasr result; labels look like 'xx/angry'."""
    pairs = [(label.split("/")[-1], score) for label, score in zip(result["labels"], result["scores"])]
    if allowed:
        pairs = [p for p in pairs if p[0] in allowed]
    return max(pairs, key=lambda p: p[1])[0]


def main():
    from funasr import AutoModel
    model = AutoModel(model="emotion2vec/emotion2vec_plus_base", hub="hf", disable_update=True)

    def predict(path):
        return model.generate(str(path), granularity="utterance", extract_embedding=False)[0]

    if sys.argv[1] == "-":  # only score a labelled set (argv[2])
        folder = pathlib.Path(sys.argv[2])
        for row in json.loads((folder / "labels.json").read_text()):
            print(f"  set asked={row['style']:10} s{row['sentence']} heard={top(predict(folder / row['file']))}")
        return

    wanted = set(RAVDESS.values())
    seen, right_all, right_five = collections.Counter(), collections.Counter(), collections.Counter()
    confused = collections.Counter()
    for path in sorted(pathlib.Path(sys.argv[1]).rglob("03-01-*.wav")):
        parts = path.stem.split("-")
        if parts[2] not in RAVDESS or parts[4] != "01" or parts[5] != "01":  # first sentence, first take
            continue
        truth, result = RAVDESS[parts[2]], predict(path)
        seen[truth] += 1
        right_all[truth] += top(result) == truth
        five = top(result, wanted)
        right_five[truth] += five == truth
        confused[f"{truth}>{five}"] += 1
    total = sum(seen.values())
    print(f"RAVDESS files={total} accuracy all-labels={sum(right_all.values()) / total:.3f} "
          f"five-labels={sum(right_five.values()) / total:.3f}")
    for name in seen:
        print(f"  {name:8} n={seen[name]} all={right_all[name] / seen[name]:.2f} five={right_five[name] / seen[name]:.2f}")
    print("  confusions:", {k: v for k, v in confused.most_common() if k.split(">")[0] != k.split(">")[1]})
    if len(sys.argv) > 2:
        folder = pathlib.Path(sys.argv[2])
        for row in json.loads((folder / "labels.json").read_text()):
            print(f"  edge asked={row['style']:8} s{row['sentence']} heard={top(predict(folder / row['file']))}")


if __name__ == "__main__":
    main()
