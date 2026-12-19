# PROMPT_MAP (task 22, 2026-12-15)

Sajib's ChatGPT prompt (Master Engine Upgrade) mapped to what the engine already has. Source: `scripts/toolbox.js` outline (1216 lines, read 2026-12-15), `cloudflare/htmlspec.ts` (SFX_NAMES, HTML_VOICES, emotion styles, speakers), CAPABILITIES.md, HANDOFF.md.
A = exists in code (test status per CAPABILITIES; 'code only' = found in code, no real test found by me). B = partial, improve. C = missing, add. Rule: do not rebuild A.

## A. Exists (do not rebuild)

- Render path: render_html (HTML + seek(t)), sharded GitHub Actions render, 1080x1920, 30/60 fps, H.264+AAC, job ids, analyze_media QC, preview + motion scan, live preview page. (tested, CAPABILITIES A3/A4/A8/A9)
- Typography: `typewriter`, `split`, `reveal`, `strike`, `mark`, `glow`, `captions`, `kinetic`, `lowerThird`, `counter`, `morph` (scramble), GSAP SplitText/DrawSVG (A3 batch 1). kinetic tested A5.
- Motion: `show`, `scene`, `stagger`, `bars`, `along` (path), `pulse`, `flip`, `maskReveal`, `wipe`, `curtain`, `draw` (SVG), `morph`, `motionBlur`, Lottie. (code; some tested A3)
- Camera: `camera`, `shake`, `quake`, `push`, `focus`, `parallax` (layers), photo parallax (A5). 
- Effects: `confetti`, `snow`, `fire`, `smoke`, `rain`, `lightning`, `ripple`, `shatter`, `explosion`, `rays`, `flare`, `vignette`, `grain`, `noise`, `scanlines`, `crt`, `glitch`, `flicker`, `chroma`, `grade`. (code only; no real test per effect found)
- Charts/diagrams: `lineChart`, `pieChart`, `barRace`, `progressRing`, `bars`, `countdown`, `clock`. 
- 3D: `draw3`, `mesh3`, `geoOf`, `orbit3`, `ring3` (own 3D drawing on canvas, code only) + Three.js scene tested by screenshot (A2). Blender on demand (A2).
- Transitions: gl-transitions via `FX.transition` + `gl_join` (A5), `splitScreen`, `wipe`, `curtain`.
- Characters: `FX.character` (12 expressions, 17 poses, child/elder, props, lip sync, emo, look), `FX.bubble` (A9, A10).
- Voice: edge voices (en x5, bn x2), Chatterbox with 15 emotion styles, 6 speakers, word times, flatness check (tasks 2-6).
- Sound: about 125 named sfx (`SFX_NAMES`: whoosh, impact, riser, ui, nature, sports, sci-fi ...), music default + url, music_volume, ducking in edit engine (A5). Loudness filter.
- Assets: Iconify, Openverse, Poly Haven (`find_asset`), Pixabay (`make_video`), `make_image` (Workers AI), rembg (on demand).
- Edit engine: layers, keyframes, filters, masks, blend, chroma key, speed ramp, freeze, reverse, stabilize, autocut, beatsync, rmbg, subs, texts (A5, A7).
- Skills (13) via `list_toolbox` incl. video-editing, capcut-powers, english-shorts, characters, bangla-video.
- QC: `analyze_media` (resolution, fps, loudness, pitch, pace, transcript match, sound tags, UNSURE words), flatness per line, preview motion scan.

## B. Partial (improve)

- Music: only a default track + a url; no mood choice, no auto ducking in render_html (tasks 12, 13). Free music licence NOT verified.
- Effects and 3D: found in code but not all tested; a quick preview test page per group (tasks 31, 34 become 'test + fill gaps', not rebuild).
- Sound pack: names exist; are they code-made? Licence of sounds not checked (task 36 = check + document).
- Transitions inside the page (not gl_join) for circle reveal, push, zoom, flash: check `maskReveal`/`wipe`/`push` first (task 32).
- Word timestamps: exist for chatterbox/edge? Auto feed to `FX.kinetic`/`captions` not verified (task 35).
- Audio QC: clipping, music-over-voice, sudden volume jumps not reported by analyze_media (task 37).
- Video QC: black/frozen frames partly (motion scan stills); no text overflow, safe-area, contact sheet report (task 39).
- Asset use: no manifest with licence/hash/duplicate check (task 38).
- Aspect ratios 16:9 and 1:1: 1280x720 preview tested; not 1:1 (task 44).

## C. Missing (add)

- Director skill: script to storyboard per script type (task 23); storyboard validator (24); genre skills beyond english-shorts (25-27, 17).
- Design tokens + contrast/safe-area checker (33).
- Script coverage + placeholder/debug text check (40).
- Single-command `make-video` skill with stage progress and retry limit (41); job safety guard (42); security review (43).
- Backward-compat test set (45); TESTING.md and .env.example (46).

## Not possible / not wanted (told to Sajib)

- Generative video, photoreal people, real action scenes: not free. JSON video builder, new MCP tools, Blender in every job, duplicate README/ARCHITECTURE: against GOAL.md and the token budget.
