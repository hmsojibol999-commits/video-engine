"""Sound events (task 12): YAMNet (521 classes, 4 MB, CPU) tags music, laughter, applause, cheering and noise.

One score per ~1 s window, every 0.48 s. A tag with a weak score is marked unsure; nothing below the floor is shown.
Needs: pip install ai-edge-litert. The model is downloaded once and checked against a fixed hash.
"""
import hashlib
import urllib.request
import zipfile
from pathlib import Path

import numpy as np

URL = "https://storage.googleapis.com/mediapipe-models/audio_classifier/yamnet/float32/latest/yamnet.tflite"
SHA256 = "4d8b4a53282dc83ef04e3e7dbc4fbc98082e34e44ed798e16c3a0cdd4c584faf"
MODEL = Path("/tmp/yamnet.tflite")
SR = 16000
WINDOW, STEP = 15600, 7680
SURE, FLOOR = 0.5, 0.2
GROUPS = {
    "music": ["Music"],
    "laughter": ["Laughter"],
    "applause": ["Applause", "Clapping"],
    "cheering": ["Cheering"],
    "noise": ["Noise", "Static", "White noise", "Pink noise", "Environmental noise", "Hiss", "Mains hum", "Hum"],
}


def load():
    from ai_edge_litert.interpreter import Interpreter
    if not MODEL.exists() or hashlib.sha256(MODEL.read_bytes()).hexdigest() != SHA256:
        data = urllib.request.urlopen(URL, timeout=60).read()
        if hashlib.sha256(data).hexdigest() != SHA256:
            raise RuntimeError("sound model file changed (hash mismatch)")
        MODEL.write_bytes(data)
    with zipfile.ZipFile(MODEL) as archive:
        labels = archive.read("yamnet_label_list.txt").decode().splitlines()
    net = Interpreter(model_path=str(MODEL))
    net.allocate_tensors()
    return net, labels


def spans_of(scores, times, offset=0.0, duration=None):
    """scores: {tag: [score per window]}. Neighbouring windows above the floor are one event."""
    events = []
    for tag, values in scores.items():
        run = []
        for i in range(len(values) + 1):
            if i < len(values) and values[i] >= FLOOR:
                run.append(i)
            elif run:
                best = max(values[k] for k in run)
                if len(run) >= 2 or best >= SURE:
                    end = times[run[-1]] + WINDOW / SR
                    events.append({"tag": tag, "start": round(offset + times[run[0]], 1),
                                   "end": round(offset + (min(end, duration) if duration else end), 1),
                                   "score": round(float(best), 2), "unsure": bool(best < SURE)})
                run = []
    return sorted(events, key=lambda e: (e["start"], e["tag"]))


def detect(samples, offset=0.0):
    """samples: float32 mono 16 kHz in -1..1."""
    net, labels = load()
    enter, leave = net.get_input_details()[0]["index"], net.get_output_details()[0]["index"]
    index = {tag: [labels.index(n) for n in names if n in labels] for tag, names in GROUPS.items()}
    scores, times = {tag: [] for tag in GROUPS}, []
    for pos in range(0, max(len(samples) - WINDOW // 2, 1), STEP):
        piece = np.zeros(WINDOW, np.float32)
        part = samples[pos:pos + WINDOW]
        piece[:len(part)] = part
        net.set_tensor(enter, piece)
        net.invoke()
        out = net.get_tensor(leave)[0]
        for tag, rows in index.items():
            scores[tag].append(float(max(out[r] for r in rows)) if rows else 0.0)
        times.append(pos / SR)
    return spans_of(scores, times, offset, len(samples) / SR)


def text_of(events):
    if not events:
        return "sounds: no music, laughter, applause, cheering or noise found"
    return "sounds: " + "; ".join(f"{e['tag']} {e['start']}-{e['end']} s ({e['score']}{', UNSURE' if e['unsure'] else ''})" for e in events[:20])
