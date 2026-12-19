# EDIT UPGRADE PLAN (CapCut-like powers for the edit engine)

Stage: PLANNING (written 2026-12-14). Do not build until Sajib says yes and picks a phase.
Goal: more CapCut-like powers, and one short plan line per power so an agent edits fast.

## Has now (read in scripts/edit_run.py, edit_job.py)

Trim/cut/join, constant speed 0.25-4, zoom and kenburns, cover/contain, 12 transitions + GL join of two clips, basic colour grade,
texts and subtitles (from transcript), word-by-word kinetic captions (overlay), punch/shake/glitch, music with ducking,
clip volume/mute, alpha overlays, photo parallax, picture crop, loudness normalize. Real-phone-clip limits: CAPABILITIES.md.

## Missing (not found in the edit scripts)

- Phase 1, small ffmpeg work: reverse, freeze frame, rotate/flip, video crop/reframe, blur background for wrong aspect, filter presets (LUT), noise reduction, stabilize.
- Phase 2, layout and motion: speed ramp (curve), keyframes (position/scale/opacity), picture-in-picture, split screen, green screen (chroma key), masks, blend modes.
- Phase 3, smart: beat sync cuts, auto silence cut, video background removal (slow on CPU), sound effects in the edit plan, caption style presets.
- Speed for the agent (with phase 1): shorter plan defaults, one call for transcribe -> subtitles -> preview, fix fx ranges in skill:video-editing (GAPS.md).

Not promised: CapCut's cloud AI effects, sticker/template library (GOAL.md: no templates).

## Method per power

Plan field -> ffmpeg filter in edit_run.py -> one test script on test media -> frame sheet check -> one line in the plan docstring and the skill -> CAPABILITIES.md A only after the test.

## Waiting for

Sajib: which phase first (suggested: phase 1)?
