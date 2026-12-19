"""Voice measures (task 11): pitch, pauses and energy over time. numpy only, no model.

Pitch uses the YIN method on 40 ms frames. It measures the whole mix: with music under the voice the number
is less trustworthy, so it is marked unsure when few frames are clearly pitched.
"""
import numpy as np

SR = 16000
FLAT_RANGE_ST, FLAT_SPREAD_ST, FLAT_LEVEL_DB = 10.0, 1.0, 2.0  # task 6: set from one calibration run (Chatterbox EN 14-17 st / spread 3.5-3.9; edge Bangla neutral 9.1 / 0.94, emotional 9.3 / 1.87); few takes, UNSURE
FRAME, HOP = 640, 160            # 40 ms, 10 ms
FMIN, FMAX = 60, 420
YIN_LIMIT = 0.15
PAUSE_DB, PAUSE_MIN = -40, 0.25  # same level as silence; shorter gaps are normal speech


def frame_pitch(frame):
    """Pitch of one frame in Hz, or None when it has no clear period."""
    lo, hi = SR // FMAX, SR // FMIN
    window = len(frame) - hi
    head = frame[:window]
    diff = np.array([np.sum((head - frame[lag:lag + window]) ** 2) for lag in range(1, hi + 1)])
    total = np.cumsum(diff)
    norm = diff * np.arange(1, hi + 1) / np.maximum(total, 1e-12)
    for i in range(lo - 1, hi - 1):
        if norm[i] < YIN_LIMIT:
            while i + 1 < hi - 1 and norm[i + 1] < norm[i]:
                i += 1
            a, b, c = norm[i - 1], norm[i], norm[i + 1]
            shift = 0.5 * (a - c) / (a - 2 * b + c) if a - 2 * b + c else 0.0
            return SR / (i + 1 + shift)
    return None


def rms_db(x):
    return float(20 * np.log10(max(float(np.sqrt(np.mean(x ** 2))) if x.size else 0.0, 1e-6)))


def variety(pts, gaps, levels, first, last):
    """How much the voice moves (task 6): pitch range (10th-90th percentile) in semitones, the spread of the
    per-sentence median pitch, and the spread of per-sentence loudness. A sentence = speech between pauses.
    The two spreads need 3 sentences with enough pitched frames, else they are None."""
    hz = np.array([h for _, h in pts])
    low, high = np.percentile(hz, [10, 90])
    edges = [first] + [x for g in gaps for x in g] + [last + 1]
    meds, loud = [], []
    for a, b in zip(edges[0::2], edges[1::2]):
        part = [h for i, h in pts if a <= i < b]
        if len(part) >= 5:
            meds.append(12 * np.log2(float(np.median(part))))
            on = levels[a:b][levels[a:b] > PAUSE_DB]
            loud.append(float(on.mean()) if on.size else 0.0)
    out = {"range_st": round(float(12 * np.log2(high / low)), 1), "sentences": len(meds),
           "spread_st": round(float(np.std(meds)), 2) if len(meds) >= 3 else None,
           "level_db": round(float(np.std(loud)), 1) if len(loud) >= 3 else None}
    out["flat"] = bool(out["range_st"] < FLAT_RANGE_ST and (out["spread_st"] is None or out["spread_st"] < FLAT_SPREAD_ST)
                       and (out["level_db"] is None or out["level_db"] < FLAT_LEVEL_DB))
    return out


def measure(samples, offset=0.0):
    """samples: float32 mono 16 kHz in -1..1."""
    levels = np.array([rms_db(samples[i:i + HOP]) for i in range(0, max(len(samples) - HOP + 1, 0), HOP)])
    active = levels > PAUSE_DB
    out = {"pitch": None, "pauses": [], "energy": [], "voice_start": None, "voice_end": None, "variety": None}
    for second in range(int(np.ceil(len(samples) / SR))):
        out["energy"].append({"t": round(offset + second, 2), "db": round(rms_db(samples[second * SR:(second + 1) * SR]), 1)})
    if not active.any():
        return out
    first, last = int(np.argmax(active)), len(active) - 1 - int(np.argmax(active[::-1]))
    out["voice_start"], out["voice_end"] = round(offset + first * HOP / SR, 2), round(offset + (last + 1) * HOP / SR, 2)
    begin = None
    gaps = []
    for i in range(first, last + 1):
        if not active[i] and begin is None:
            begin = i
        elif active[i] and begin is not None:
            length = (i - begin) * HOP / SR
            if length >= PAUSE_MIN:
                gaps.append((begin, i))
                out["pauses"].append({"start": round(offset + begin * HOP / SR, 2), "length": round(length, 2)})
            begin = None
    values, pts, looked = [], [], 0
    for i in range(first, last + 1, 3):
        frame = samples[i * HOP:i * HOP + FRAME].astype(np.float64)
        if len(frame) < FRAME or rms_db(frame) <= PAUSE_DB:
            continue
        looked += 1
        hz = frame_pitch(frame)
        if hz:
            values.append(hz)
            pts.append((i, hz))
    if len(values) >= 10:
        low, mid, high = np.percentile(values, [10, 50, 90])
        share = len(values) / looked
        out["pitch"] = {"median_hz": round(float(mid)), "low_hz": round(float(low)), "high_hz": round(float(high)),
                        "pitched_share": round(share, 2), "unsure": share < 0.35}
        out["variety"] = variety(pts, gaps, levels, first, last)
    return out


def text_of(voice):
    lines = []
    p = voice["pitch"]
    if p:
        lines.append(f"pitch: median {p['median_hz']} Hz, range {p['low_hz']}-{p['high_hz']} Hz"
                     + (" (UNSURE: little clear pitch, music or noise?)" if p["unsure"] else ""))
    else:
        lines.append("pitch: not measurable")
    v = voice.get("variety")
    if v:
        lines.append(f"movement: pitch range {v['range_st']} semitones"
                     + (f", sentence pitch spread {v['spread_st']} st" if v["spread_st"] is not None else "")
                     + (f", sentence loudness spread {v['level_db']} dB" if v["level_db"] is not None else "")
                     + (" -> FLAT (UNSURE: limits are starting guesses; speech only, music or noise can hide it)" if v["flat"] else ""))
    pauses = voice["pauses"]
    if pauses:
        longest = max(pauses, key=lambda x: x["length"])
        lines.append(f"pauses: {len(pauses)} of {PAUSE_MIN} s or more, average {sum(x['length'] for x in pauses) / len(pauses):.2f} s, "
                     f"longest {longest['length']} s at {longest['start']} s")
    else:
        lines.append("pauses: none")
    return "\n".join(lines)
