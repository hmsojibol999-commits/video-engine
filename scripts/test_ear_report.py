"""Tests for ear_report formatting and trust labels (pure python; no audio, no models)."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import ear_report as er  # noqa: E402

assert "UNSURE" in er.verdict("level") and "not measured" in er.verdict("level")
assert "UNSURE" in er.verdict("emotion")      # measured 0.93 on acted speech but TTS not verified
assert "UNSURE" in er.verdict("naturalness")  # n=18 is under 30
assert "UNSURE" in er.verdict("sfx onset")    # n=13 is under 30

levels = {"lines": [{"level_db": -20.1, "pitch_hz": 150, "words_per_s": 2.5, "style": "sad"},
                    {"level_db": -19.0, "pitch_hz": 160, "words_per_s": 3.0}],
          "jumps": [{"at": 4.0, "change_lu": 7.5}]}
text = er.render(levels)
assert "line 0" in text and "asked=sad" in text and "+7.5 LU" in text and "how far to trust" in text
assert "emotion" not in text.split("how far to trust")[1]  # model checks only when asked
full = er.render(levels, [{"name": "pop", "at": 1.0, "onset_delay": 0.0, "peak_delay": 0.02}],
                 [{"emotion": "neutral", "mos": 4.4}, {"emotion": "sad", "mos": 4.1}])
assert "heard=neutral" in full and "MOS 4.1" in full and "pop@1.0s" in full and "naturalness:" in full
assert er.render({"lines": [], "jumps": []}).count("loudness jumps: none") == 1
assert callable(er.run)  # analyze_media ear option calls run(path, lines, models)
print("PASS test_ear_report")
