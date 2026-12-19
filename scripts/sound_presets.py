"""Sound presets, reverb, layering and onset detection (numpy only). T18, not wired into render_html yet.

A preset is a NAME that carries mix numbers, so the agent does not tune by hand.
The page's window.SFX already plays sfx: do not also pass sfx to render_html.
"""
import numpy as np

SR = 44100

# music_volume: 0-1 gain of the music bed. duck: how much music drops under voice (0-1, 1 = full duck).
# sfx_gain: gain of sfx against voice. reverb_mix/reverb_decay: wet share and tail length (seconds) for sfx.
PRESETS = {
    "clean":    dict(music_volume=0.20, duck=0.60, sfx_gain=0.70, reverb_mix=0.00, reverb_decay=0.0),
    "punchy":   dict(music_volume=0.22, duck=0.70, sfx_gain=0.90, reverb_mix=0.08, reverb_decay=0.25),
    "cinematic": dict(music_volume=0.28, duck=0.55, sfx_gain=0.80, reverb_mix=0.25, reverb_decay=0.90),
    "calm":     dict(music_volume=0.16, duck=0.50, sfx_gain=0.55, reverb_mix=0.12, reverb_decay=0.50),
}
DEFAULT = "clean"


def preset(name=None):
    """Return a copy of the preset dict; unknown or empty name gives the default."""
    return dict(PRESETS.get(name or DEFAULT, PRESETS[DEFAULT]))


def reverb(x, mix=0.15, decay=0.5, seed=7):
    """Add a seeded noise-tail reverb. Output is len(x) + tail long; the dry onset stays in place."""
    x = np.asarray(x, float)
    if mix <= 0 or decay <= 0 or len(x) == 0:
        return x.copy()
    n_ir = int(decay * SR)
    t = np.arange(n_ir) / SR
    ir = np.random.default_rng(seed).standard_normal(n_ir) * np.exp(-6.9 * t / decay)  # -60 dB at decay
    ir[0] = 0.0
    ir /= max(float(np.sqrt(np.sum(ir ** 2))), 1e-9)
    n = len(x) + n_ir
    size = 1 << (n - 1).bit_length()
    wet = np.fft.irfft(np.fft.rfft(x, size) * np.fft.rfft(ir, size), size)[:n]
    dry = np.concatenate([x, np.zeros(n_ir)])
    return (1 - mix) * dry + mix * wet


def layer(parts, limit=0.98):
    """parts: list of (start_seconds, samples, gain). Sum them; scale down only if the peak passes limit."""
    if not parts:
        return np.zeros(1)
    end = max(int(at * SR) + len(x) for at, x, _ in parts)
    out = np.zeros(end)
    for at, x, g in parts:
        i = int(at * SR)
        out[i:i + len(x)] += np.asarray(x, float) * g
    m = float(np.max(np.abs(out)))
    return out * (limit / m) if m > limit else out


def onsets(x, sr=SR, hop=0.005, rise=6.0, min_gap=0.08):
    """Onset times (seconds) from the energy envelope: a frame much louder than the local past."""
    x = np.asarray(x, float)
    h = max(1, int(hop * sr))
    n = len(x) // h
    if n < 4:
        return []
    env = np.sqrt(np.mean(x[: n * h].reshape(n, h) ** 2, axis=1)) + 1e-6
    floor = max(float(np.max(env)) * 0.05, 1e-5)
    out, last = [], -1e9
    for i in range(2, n):
        past = float(np.mean(env[max(0, i - 8):i - 1]))
        if env[i] > floor and env[i] > rise * past and i * hop - last >= min_gap:
            out.append(i * hop)
            last = i * hop
    return out
