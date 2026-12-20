# EMOTION BASELINE (project engine-emotion-and-range, task 1, 2026-12-15)

What the voice does TODAY, so later tasks can show the change. Nothing here was changed by task 1.

## Measured (analyze_media, Ep01 v1, job c4de836d387b4782ab2b5ca149bacf0a, 55.7 s)

- pitch: median 130 Hz, range 66-222 Hz. Whole mixed track (voice + music), NOT per line. Music may disturb it: unsure.
- speed: 128 words/min, 144 without long pauses.
- loudness -16.1 LUFS, range 2.6 LU.
- pauses: 'none' (silences >= 0.5 s). The music bed fills the gaps, so the pause check is blind under music.
- Whisper: 27 of 114 words UNSURE because music was detected under them.
- NOT measurable yet: pitch range per line, pace variety per line, flatness. That is task 6.
- So: 'how robotic is it' is NOT answered by these numbers. Sajib's ear said the voice is fine for English lessons; for emotion stories it is not verified.

## Read in code (scripts/voice_chatterbox.py, scripts/render_html.py)

- 5 roles only: hook, teach, example, calm, cta = (exaggeration, cfg) 0.85/0.30, 0.75/0.35, 0.70/0.40, 0.55/0.50, 0.80/0.35.
- pick_role is a guess: line 0 = hook, last line = cta, a few English phrases = calm or teach, all others = example. No mood is read from the text.
- Fixed numbers: PACE 0.84, SENTENCE_GAP 0.7, default pause between lines 0.55 (chatterbox) or 0.35 (edge).
- Cache key holds role, so a new emotion = new cache entries; bump CACHE_VERSION when presets change.
- render_html tool schema limits voiceover style to those 5 roles (enum). Task 2 must widen the check on the server side.
- One voice per video unless a line sets voice. Chatterbox is used only for voices starting with en-.
- Bangla and every non-English line: edge-tts, only rate is passed (no pitch, volume or style).
- Chatterbox Multilingual may not list Bangla: NOT verified, test before promising.

## Plan hooks

- Task 2: emotion names -> (exaggeration, cfg, pace, pause) table; validate on the server, not as an enum.
- Task 5: edge-tts Bangla gets rate and pitch per emotion.
- Task 6: per-line pitch range and pace variety in analyze_media; compare with the numbers above.
