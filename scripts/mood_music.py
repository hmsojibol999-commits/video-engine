"""Mood music made by code (numpy only, nothing to download, so no licence question).

make(mood, seconds, seed=1) -> float numpy array at 44100 Hz, peak about 0.5, fades in and out.
Moods: happy sad tense epic calm funny romantic. Same inputs give the same sound (seeded).
render_html asks for it when spec music is one of these names. Soft on purpose: the voice stays on top.
"""
import numpy as np

SR = 44100
MOODS = ("happy", "sad", "tense", "epic", "calm", "funny", "romantic")

# kind -> (harmonics (multiple, amount), attack s, decay per s, release s)
KINDS = {
    "pluck": (((1, 1.0), (2, 0.35), (3, 0.12)), 0.005, 5.0, 0.08),
    "bell": (((1, 1.0), (2.76, 0.30), (4.1, 0.15)), 0.003, 2.6, 0.2),
    "marimba": (((1, 1.0), (4, 0.20)), 0.002, 9.0, 0.05),
    "bass": (((1, 1.0), (2, 0.40)), 0.01, 1.8, 0.1),
    "pad": (((1, 1.0), (2, 0.30), (3, 0.12)), 0.9, 0.0, 0.9),
    "strings": (((1, 1.0), (2, 0.5), (3, 0.33), (4, 0.25), (5, 0.2), (6, 0.16)), 0.6, 0.0, 0.7),
}


def hz(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


def note(mix, midi, at, length, vol, kind):
    harm, att, dec, rel = KINDS[kind]
    i = int(at * SR)
    if i >= len(mix) or length <= 0:
        return
    n = min(int(length * SR), len(mix) - i)
    t = np.arange(n) / SR
    f = hz(midi)
    detune = (1.0, 1.003, 0.997) if kind in ("pad", "strings") else (1.0,)
    wave = sum(a * np.sin(2 * np.pi * f * m * d * t) for m, a in harm for d in detune) / len(detune)
    end = np.clip((length - t) / max(rel, 1e-3), 0, 1)
    env = np.minimum(1, t / att) * np.exp(-dec * t) * end
    mix[i:i + n] += wave * env * vol


def chord(mix, midis, at, length, vol, kind="pad"):
    for m in midis:
        note(mix, m, at, length, vol, kind)


def kick(mix, at, vol=0.5, low=45.0, high=130.0, decay=9.0):
    i = int(at * SR)
    if i >= len(mix):
        return
    n = min(int(0.35 * SR), len(mix) - i)
    t = np.arange(n) / SR
    f = low + (high - low) * np.exp(-30 * t)
    phase = 2 * np.pi * np.cumsum(f) / SR
    mix[i:i + n] += np.sin(phase) * np.exp(-decay * t) * vol


def tick(mix, at, rng, vol=0.05, length=0.05):
    """Shaker or hat: a short burst of high-passed noise."""
    i = int(at * SR)
    if i >= len(mix):
        return
    n = min(int(length * SR), len(mix) - i)
    t = np.arange(n) / SR
    noise = np.diff(rng.standard_normal(n + 1))
    mix[i:i + n] += noise * np.exp(-60 * t) * vol


def _bars(seconds, bpm, beats=4):
    bar = beats * 60.0 / bpm
    return bar, int(seconds // bar) + 1


def happy(mix, seconds, rng):
    bar, count = _bars(seconds, 120)
    beat = bar / 4
    chords = [(60, 64, 67), (55, 59, 62), (57, 60, 64), (53, 57, 60)]
    for b in range(count):
        c = chords[b % 4]
        at = b * bar
        chord(mix, c, at, bar + 0.2, 0.035)
        for k in (0, 2):
            note(mix, c[0] - 12, at + k * beat, beat * 1.8, 0.2, "bass")
            kick(mix, at + k * beat, 0.22)
        for n in range(8):
            note(mix, c[(n * 2 + b) % 3] + 12, at + n * beat / 2, beat * 0.9, 0.07, "pluck")
            tick(mix, at + n * beat / 2 + beat / 4, rng, 0.03)


def sad(mix, seconds, rng):
    bar, count = _bars(seconds, 58)
    beat = bar / 4
    chords = [(57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)]
    for b in range(count):
        c = chords[b % 4]
        at = b * bar
        chord(mix, c, at, bar + 0.4, 0.05, "strings")
        note(mix, c[0] - 12, at, bar, 0.14, "bass")
        for n, k in enumerate((0, 1, 2, 1)):
            if (b + n) % 3 != 2:
                note(mix, c[k] + 12, at + n * beat, beat * 2.2, 0.075, "bell")


def tense(mix, seconds, rng):
    n = len(mix)
    chord(mix, (38, 39, 50), 0, seconds + 1, 0.06, "strings")
    t = np.arange(n) / SR
    mix += np.sin(2 * np.pi * hz(86) * t) * (0.012 + 0.012 * np.sin(2 * np.pi * 0.17 * t)) * np.sin(2 * np.pi * 6.0 * t) ** 2
    at = 0.3
    while at < seconds:
        gap = max(0.5, 1.0 - 0.45 * min(1.0, at / max(seconds, 1)))  # the pulse speeds up
        kick(mix, at, 0.32, 40.0, 95.0, 11.0)
        kick(mix, at + gap * 0.22, 0.22, 40.0, 85.0, 11.0)
        at += gap
    for s in np.arange(2.0, seconds, 7.0):
        note(mix, 74, s, 2.5, 0.025, "bell")


def epic(mix, seconds, rng):
    bar, count = _bars(seconds, 88)
    beat = bar / 4
    chords = [(50, 53, 57), (46, 50, 53), (53, 57, 60), (48, 52, 55)]
    for b in range(count):
        c = chords[b % 4]
        at = b * bar
        chord(mix, c, at, bar + 0.3, 0.05, "strings")
        chord(mix, [m + 12 for m in c], at, bar + 0.3, 0.03, "strings")
        note(mix, c[0] - 24, at, bar, 0.22, "bass")
        for k in (0, 2):
            kick(mix, at + k * beat, 0.5, 50.0, 90.0, 5.0)
        if b % 4 == 3:
            for r in range(8):
                kick(mix, at + 3 * beat + r * beat / 8, 0.12 + 0.03 * r, 55.0, 85.0, 8.0)
        for n in range(4):
            note(mix, c[n % 3] + 24, at + n * beat, beat * 0.9, 0.04, "pluck")


def calm(mix, seconds, rng):
    bar, count = _bars(seconds, 66)
    beat = bar / 4
    chords = [(60, 64, 67, 71), (57, 60, 64, 67), (53, 57, 60, 64), (55, 59, 62, 64)]
    for b in range(count):
        c = chords[b % 4]
        at = b * bar
        chord(mix, c, at, bar + 0.8, 0.04)
        note(mix, c[0] - 12, at, bar, 0.1, "bass")
        for n in range(4):
            note(mix, c[(n + b) % 4] + 12, at + n * beat + 0.1, beat * 2.0, 0.05, "bell")


def funny(mix, seconds, rng):
    bar, count = _bars(seconds, 132)
    beat = bar / 4
    chords = [(60, 64, 67), (60, 64, 67), (65, 69, 72), (67, 71, 74)]
    melody = [0, 2, 1, 2, 0, 1, 2, 1]
    for b in range(count):
        c = chords[b % 4]
        at = b * bar
        for k in range(4):
            note(mix, c[0] - 12 + (7 if k % 2 else 0), at + k * beat, beat * 0.5, 0.18, "bass")
        for n in range(8):
            if (n + b) % 4 != 3:
                note(mix, c[melody[n]] + 12 + (12 if n % 4 == 1 else 0), at + n * beat / 2, 0.13, 0.11, "marimba")
            tick(mix, at + n * beat / 2 + beat / 4, rng, 0.03, 0.03)
        kick(mix, at, 0.2)
        kick(mix, at + 2 * beat, 0.2)


def romantic(mix, seconds, rng):
    bar, count = _bars(seconds, 72)
    beat = bar / 4
    chords = [(53, 57, 60, 64), (50, 53, 57, 60), (58, 62, 65, 69), (48, 52, 55, 58)]
    for b in range(count):
        c = chords[b % 4]
        at = b * bar
        chord(mix, c, at, bar + 0.5, 0.04, "strings")
        note(mix, c[0] - 12, at, bar / 2, 0.13, "bass")
        note(mix, c[2] - 12, at + bar / 2, bar / 2, 0.1, "bass")
        for n in range(8):
            note(mix, c[[0, 1, 2, 3, 2, 1, 2, 1][n]] + 12, at + n * beat / 2, beat * 1.4, 0.06, "bell")


BUILDERS = {"happy": happy, "sad": sad, "tense": tense, "epic": epic, "calm": calm, "funny": funny, "romantic": romantic}


def make(mood, seconds, seed=1):
    if mood not in BUILDERS:
        raise ValueError(f"unknown mood {mood!r}; use one of {', '.join(MOODS)}")
    seconds = max(1.0, float(seconds))
    mix = np.zeros(int(seconds * SR) + SR)
    BUILDERS[mood](mix, seconds, np.random.default_rng(seed))
    mix = mix[: int(seconds * SR)]
    fade_in = min(0.6, seconds / 4)
    fade_out = min(2.0, seconds / 3)
    t = np.arange(len(mix)) / SR
    mix *= np.minimum(1, t / fade_in) * np.minimum(1, (seconds - t) / fade_out)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.5 / peak
    return mix
