# AV_INVENTORY (task A1, project av-intelligence-engine, 2026-12-18)

What analyze_media and its helpers do today. Read from the code (not re-run): scripts/analyze_media.py, analyze_job.py, analyze_compare.py, sound_events.py, voice_measures.py, ear_report.py, transcribe_fallback.py, src/analyze-flow.ts, cloudflare/analyze-tool.ts.

## DONE (measured, with times)
- Probe, loudness (LUFS, true peak), silences (start/end/long), clipping, sudden level jumps.
- Picture: black spans, frozen spans, scene changes, blurry/plain spans (UNSURE label), repeated frames, frame hitches, transition peaks.
- Images for Claude: spectrogram.jpg, wave.jpg, frames.jpg (N frames, time labels), transition sheets, problem sheet.
- findings_of (list of problems) and timeline_of (one list per second joining loudness, silence, clipping, sound tags, picture problems).
- Words with times: Cloudflare whisper-large-v3-turbo in chunks (analyze-flow.ts), fallback faster-whisper small.en on the runner. Speed, pauses, words over sounds.
- Sound events: YAMNet on CPU (music, laughter, applause, cheering, noise; weak score = UNSURE).
- Voice: pitch, pace, energy (voice_measures); emotion2vec and UTMOS with ear_report --models (slow, CPU).
- Compare before/after: word diff plus picture diff once per second at 64x36 gray (analyze_compare.py).

## PARTIAL
- Frame picker: frames are evenly spaced, or at transitions, or at problems. NOT at word starts/ends, sfx onsets or motion peaks (A2).
- Timeline says WHEN something is wrong, not WHAT is in the picture.
- Findings carry MEASURED/UNSURE wording in text only; no fixed source and confidence fields (A4).

## MISSING (no hit in the scripts above for OCR, CLIP, optical flow, detector, palette; other folders not searched)
- OCR of on-screen text, optical flow / motion peaks, CLIP/SigLIP text-image match, object or face detector, colour palette of a video.
- Evidence fusion in one report with source + confidence per finding (A4).
- vision_provider adapter (A5), video_manifest.json (B1).

## Rule for later tasks
Extend analyze_media.py and its report.json; do not add a second analyzer. New sensors are optional steps with their own UNSURE label.
