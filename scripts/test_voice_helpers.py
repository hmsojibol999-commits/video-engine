"""Pure-helper test for voice_chatterbox (needs only numpy): python scripts/test_voice_helpers.py"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import voice_chatterbox as cb

plain = cb.gap_after("It is fine.", 0.7, 0, 0)
question = cb.gap_after("Is it fine?", 0.7, 0, 0)
shout = cb.gap_after("It is fine!", 0.7, 0, 0)
dots = cb.gap_after("It is fine...", 0.7, 0, 0)
assert dots > plain > question > shout, (dots, plain, question, shout)
assert cb.gap_after("It is fine.", 0.7, 3, 2) == cb.gap_after("It is fine.", 0.7, 3, 2)
values = {cb.gap_after("Same.", 0.7, n, m) for n in range(5) for m in range(5)}
assert len(values) > 3, values
for v in values:
    assert 0.63 <= v <= 0.77, v
assert cb.gap_after("Hi.", 5.0, 0, 0) <= 2.0
assert cb.gap_after("Hi.", 0.0, 0, 0) >= 0.15
assert cb.sentence_tempo(0, 1) == 1.0
assert cb.sentence_tempo(0, 3) == 1.0
assert cb.sentence_tempo(2, 3) == 0.96
assert cb.CACHE_VERSION == "v6"
import voice_edge as ve
assert ve.edge_settings({"text": "x"}, "bn-BD-NabanitaNeural", 0) == ("bn-BD-NabanitaNeural", 0, 0, 0)
assert ve.edge_settings({"speaker": "man"}, "bn-BD-NabanitaNeural", 0)[0] == "bn-BD-PradeepNeural"
assert ve.edge_settings({"speaker": "woman"}, "en-US-AriaNeural", 0)[0] == "en-US-JennyNeural"
assert ve.edge_settings({"speaker": "man", "voice": "en-GB-RyanNeural"}, "en-US-AriaNeural", 0)[0] == "en-GB-RyanNeural"
_sad, _hap = ve.edge_settings({"style": "sad"}, "x", 0), ve.edge_settings({"style": "happy"}, "x", 0)
assert _sad[1] < 0 < _hap[1] and _sad[2] < 0 < _hap[2] and _sad[3] < 0
assert ve.edge_settings({"style": "sad:1.5"}, "x", 0)[1] < _sad[1]
assert ve.edge_settings({"style": "hook"}, "x", 10) == ("x", 10, 0, 0)
assert ve.edge_settings({"style": "tired"}, "x", -45)[1] == -50
assert ve.edge_settings({"speaker": "boy"}, "x", 0)[2] > 0 > ve.edge_settings({"speaker": "old_man"}, "x", 0)[2]
assert cb.split_role("sad:1.2@boy") == ("sad:1.2", "boy")
assert cb.split_role("sad@robot") == ("sad", "")
assert cb.split_role("sad") == ("sad", "")
assert cb.known_role("sad:0.5@old_man") and cb.known_role("hook") and not cb.known_role("sad@robot")
assert cb.settings("sad:1.2@boy") == cb.settings("sad:1.2")
assert cb.line_role({"text": "Hi.", "style": "sad", "speaker": "boy"}, 0, 3) == "sad@boy"
assert cb.line_role({"text": "Hi.", "style": "sad"}, 1, 3) == "sad"
assert cb.line_role({"text": "Hi.", "speaker": "man"}, 0, 3) == "hook@man"
import numpy as np
t = np.arange(24000) / 24000
f0 = cb.estimate_pitch(0.3 * np.sin(2 * np.pi * 150 * t), 24000)
assert f0 and 140 < f0 < 160, f0
assert cb.estimate_pitch(0.1 * np.random.RandomState(0).randn(24000), 24000) is None
assert cb.estimate_pitch(np.zeros(24000), 24000) is None
assert abs(cb.shift_factor("woman", 160) - 205 / 160) < 0.001
assert cb.shift_factor("boy", 100) == cb.SHIFT_MAX and cb.shift_factor("man", 300) == cb.SHIFT_MIN
assert cb.shift_factor("robot", 150) == 1.0 and cb.shift_factor("man", None) == 1.0
assert cb.tempo_filters(0.84) == "atempo=0.8400"
assert cb.tempo_filters(0.3).count("atempo") == 2 and cb.tempo_filters(3.0).count("atempo") == 2
sad = cb.settings("sad")
assert sad[2] < 1.0 < cb.settings("excited")[2]
calls = []
logs = []


def flaky(jobs, log=print):
    calls.append(1)
    if len(calls) < 2:
        raise RuntimeError("boom")
    return [["w"]], ["ok"]


def broken(jobs, log=print):
    raise ValueError("dead")


def fine(jobs, log=print):
    calls.append(2)
    return [["x"]], []


one = [("t", "hook", 0, "p.wav")]
w, n, e = cb.synthesize_safe(one, log=logs.append, synth=flaky)
assert e is None and w == [["w"]] and n == ["ok"] and len(calls) == 2 and "try 1 of 2" in logs[0], (w, n, e, calls, logs)
calls.clear()
w, n, e = cb.synthesize_safe(one, log=logs.append, synth=fine)
assert e is None and w == [["x"]] and calls == [2]
logs.clear()
w, n, e = cb.synthesize_safe(one, log=logs.append, synth=broken)
assert w is None and n == [] and isinstance(e, ValueError) and len(logs) == 2, (w, n, e, logs)
note = cb.fallback_note(e, 3)
assert note.startswith("FALLBACK") and "ValueError" in note and "3 line" in note and "edge" in note
import os
os.environ.pop("STABLE_SEED", None)
assert cb.seed_index(3, "Hi.", "sad", 0) == 3
off_key = cb._cache_key("Hi.", "sad", 0)
os.environ["STABLE_SEED"] = "1"
assert cb.seed_index(0, "Hi.", "sad", 0) == cb.seed_index(7, "Hi.", "sad", 0)
assert cb.seed_index(0, "Hi.", "sad", 0) != cb.seed_index(0, "Bye.", "sad", 0)
assert cb._cache_key("Hi.", "sad", 0) != off_key
os.environ.pop("STABLE_SEED")
assert cb._cache_key("Hi.", "sad", 0) == off_key
print("voice helpers OK", sorted(values))
