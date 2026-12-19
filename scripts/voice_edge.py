"""Emotion and speaker settings for edge-tts lines (Bangla, or English when Chatterbox is off). Pure Python.

edge-tts can change rate, pitch (Hz) and volume (%) only, so an emotion here is a small move of those three.
All numbers are starting guesses: NOT judged by ear yet (task 6 measures them, Sajib's ear decides).
"""

# emotion: (rate %, pitch Hz, volume %) at intensity 1.0
EDGE_EMOTIONS = {
    "happy": (8, 12, 5),
    "excited": (14, 18, 10),
    "sad": (-18, -12, -15),
    "tender": (-12, -6, -10),
    "angry": (6, -4, 15),
    "scared": (10, 14, -5),
    "whisper": (-10, -8, -45),
    "serious": (-8, -6, 0),
    "funny": (4, 10, 5),
    "tired": (-22, -14, -15),
}

_MAN = {"en": "en-US-GuyNeural", "bn": "bn-BD-PradeepNeural"}
_WOMAN = {"en": "en-US-JennyNeural", "bn": "bn-BD-NabanitaNeural"}
# speaker: (voice by language, extra pitch Hz, extra rate %)
EDGE_SPEAKERS = {
    "man": (_MAN, 0, 0),
    "woman": (_WOMAN, 0, 0),
    "boy": (_MAN, 45, 6),
    "girl": (_WOMAN, 35, 6),
    "old_man": (_MAN, -8, -14),
    "old_woman": (_WOMAN, -8, -14),
}


def edge_settings(line, spec_voice, rate):
    """(voice, rate %, pitch Hz, volume %) for one edge-tts line.
    A voice written on the line wins; a speaker picks the man/woman voice of the video's language."""
    voice = line.get("voice") or spec_voice
    pitch, volume = 0, 0
    speaker = EDGE_SPEAKERS.get(str(line.get("speaker") or "").lower())
    if speaker:
        voices, dpitch, drate = speaker
        if not line.get("voice"):
            voice = voices["bn" if str(spec_voice).startswith("bn-") else "en"]
        pitch += dpitch
        rate += drate
    name, _, power = str(line.get("style") or "").lower().partition(":")
    if name in EDGE_EMOTIONS:
        try:
            k = min(1.5, max(0.3, float(power))) if power else 1.0
        except ValueError:
            k = 1.0
        r, p, v = EDGE_EMOTIONS[name]
        rate += round(r * k)
        pitch += round(p * k)
        volume += round(v * k)
    return voice, max(-50, min(50, int(rate))), max(-100, min(100, pitch)), max(-90, min(30, volume))
