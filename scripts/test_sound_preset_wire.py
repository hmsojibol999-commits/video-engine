"""Test the SOUND_PRESET wiring in render_html (flag off = no change). Needs numpy + playwright import only."""
import os
import pathlib
import sys
import tempfile
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_html as r


def energy(path, a, b):
    with wave.open(str(path)) as w:
        assert w.getsampwidth() == 2, w.getsampwidth()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float) / 32768
        sr = w.getframerate()
    return float(np.sum(x[int(a * sr):int(b * sr)] ** 2))


def run(flag, spec_extra):
    if flag:
        os.environ["SOUND_PRESET"] = "1"
    else:
        os.environ.pop("SOUND_PRESET", None)
    spec = {"music_volume": 0.35, **spec_extra}
    got = r.apply_preset(spec)
    return spec, got


def main():
    spec, got = run(False, {"sound_preset": "cinematic"})
    assert got is None and spec["music_volume"] == 0.35 and r.PRESET is None  # flag off: nothing changes
    spec, got = run(True, {})
    assert got is None and spec["music_volume"] == 0.35  # flag on, no preset named: nothing changes
    spec, got = run(True, {"sound_preset": "cinematic"})
    assert got and spec["music_volume"] == r.PRESET["music_volume"] != 0.35
    spec, got = run(True, {"sound_preset": "nonsense"})
    assert got and got["music_volume"] == 0.20  # unknown name falls back to the default preset

    cues = [{"at": 0.2, "name": "blip", "volume": 0.8}]
    with tempfile.TemporaryDirectory() as d:
        os.chdir(d)
        r.OUT = pathlib.Path(d)
        run(False, {"sound_preset": "cinematic"})
        dry = pathlib.Path(d) / "dry.wav"
        assert r.sfx_track(cues, 3.0, dry) == 1
        run(True, {"sound_preset": "cinematic"})
        wet = pathlib.Path(d) / "wet.wav"
        assert r.sfx_track(cues, 3.0, wet) == 1
        tail_dry, tail_wet = energy(dry, 1.5, 2.5), energy(wet, 1.5, 2.5)
        assert tail_wet > tail_dry * 5 + 1e-9, (tail_dry, tail_wet)  # reverb tail exists only with the preset
    os.environ.pop("SOUND_PRESET", None)
    print("ok sound preset wiring")


if __name__ == "__main__":
    main()
