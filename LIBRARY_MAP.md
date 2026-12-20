# LIBRARY_MAP (লাইব্রেরি ম্যাপ)

Candidate libraries and powers for the growing toolbox (see `GOAL.md`). Written 2026-12-13 by project `all-in-one-toolbox`.

How to read: **VERIFIED** = read on the official page or package page in this research (source named). **NOT VERIFIED** = recalled from memory or not found; check it before adding. Never add a library on a NOT VERIFIED line without checking first.

Fit rules (from `GOAL.md`): free license, works offline in the render page, driven by `seek(t)` as a pure function of t, one wrapper, one doc line, one test.

## A. Already in the toolbox (from `list_toolbox`, 2026-12-13)

GSAP 3 (core), the `FX` helpers (motion, text, camera, look, charts, particles), the mini 3D engine `FX.d3`, about 40 built-in icons, 150+ synthesized sounds, Edge TTS (bn-BD voices), Chatterbox (English), `find_asset` (icons, CC0 photos, models, textures, hdri), `make_image`, installed fonts (only one Bangla font: Noto Sans Bengali).
Known gap stated in `list_toolbox`: realistic video clips are not available.

## B. Candidates by category

| Category | Candidate | License | Seek(t) fit | Status |
|---|---|---|---|---|
| Animation | GSAP plugins (SplitText, MorphSVG, DrawSVG, Flip, MotionPath) | GSAP Standard "No Charge" license: free incl. commercial, plugins too (not MIT/OSI). The license has a "Prohibited Use" section; I could not read its text, so whether our tool counts is NOT VERIFIED. | Good: same GSAP timeline we already seek | License VERIFIED (gsap.com/standard-license, Webflow post); Prohibited Use NOT VERIFIED |
| Animation | lottie-web | MIT | Good: `goToAndStop(value, isFrame)` seeks to a frame or time | License + seek API VERIFIED (airbnb/lottie-web). Bundle size NOT VERIFIED. Each Lottie *file* has its own license: check per file. |
| Animation | dotLottie web player | MIT | Not checked | npm page shows MIT, 6.96 MB unpacked; seek API NOT VERIFIED |
| Transitions | gl-transitions (GLSL, many transitions) | Each transition has its own `license` field. Filter to MIT-only. Collection license NOT VERIFIED. | Good: a transition is a pure function of progress | Shape + JSON/script distribution VERIFIED (npm). Needs WebGL: Chromium software WebGL works in our runner (CAPABILITIES A, Three.js screenshot). |
| 3D | three.js | MIT | Good if we drive time ourselves and render on demand | VERIFIED (npm shows MIT; license file read). npm package is 30.3 MB unpacked; the built file we would ship is smaller (size NOT VERIFIED). |
| Charts | Apache ECharts | Apache-2.0 | Needs animation off and one `setOption` per t: NOT VERIFIED | License VERIFIED (echarts.apache.org, npm) |
| Charts, maps | D3 (d3-geo, d3-scale, d3-shape) | ISC (from memory) | Good (pure functions) | NOT VERIFIED |
| Text | KaTeX (math) | MIT (from memory) | Good (static render, we animate the wrapper) | NOT VERIFIED |
| Text | code highlighting (Shiki or Prism) | MIT (from memory) | Good | NOT VERIFIED |
| Text | rough-notation, rough.js (hand-drawn marks) | MIT (from memory) | Needs seek wrapper | NOT VERIFIED |
| Diagrams | Mermaid | MIT (from memory) | Static render then animate | NOT VERIFIED |
| Physics | Matter.js | MIT (from memory) | Only with a fixed time step simulated from t=0 | NOT VERIFIED |
| Fonts (Bangla) | Hind Siliguri, Noto Serif Bengali, Tiro Bangla, Baloo Da 2 and similar | OFL (from memory) | n/a (fonts) | NOT VERIFIED. Today only Noto Sans Bengali is installed. |
| Voice (Bangla) | facebook/mms-tts-ben (MMS) | **CC-BY-NC 4.0: non-commercial.** Also non-deterministic: needs a fixed seed. | n/a | License VERIFIED (model card). Blocked if videos are sold or monetized; user must decide. |
| Voice (Bangla) | BnTTS (XTTS-based, few-shot speaker adaptation) | NOT VERIFIED (XTTS-family licenses can be non-commercial) | n/a | Exists per the paper (arXiv 2502.05729); weights, license, speed NOT VERIFIED |
| Video clips | ffmpeg compositing of stock or user clips under our HTML | ffmpeg is already in the render image | Pure function of t if clip time = t | The biggest gap (`list_toolbox` says clips are not available). Design NOT VERIFIED. Footage: `make_video` already uses Pixabay stock. |
| Assets | Iconify, Openverse CC0/PDM, Poly Haven CC0 | per set | n/a | Already in `find_asset` (CAPABILITIES A). Openverse answered 403 from a runner at test time (CAPABILITIES C). |

## C. Priority batches (proposal; the user picks)

1. **Batch 1 (small, safe) [built on dev 2026-12-13; real render preview OK for SplitText, DrawSVG, Lottie, gl-transitions; MorphSVG/MotionPath/Flip/CustomEase purity NOT VERIFIED]:** GSAP plugins, lottie-web, gl-transitions (MIT-only). Reason: GSAP is already loaded, Lottie and transitions are the most visible upgrade, all are small.
2. **Batch 2 (Bangla quality):** Bangla fonts (verify OFL), then check Bangla voice options; the user decides about non-commercial licenses first.
3. **Batch 3 (biggest gap):** video clip compositing with ffmpeg.
4. **Batch 4 (text):** KaTeX, code highlighting, rough-notation.
5. **Batch 5 (data):** D3 / d3-geo for maps, ECharts for rich charts.
6. **Batch 6 (3D):** real three.js beside our mini `FX.d3`.
7. **Batch 7 (extras):** Matter.js (fixed step), Mermaid.

## D. Open questions for the user

- Will videos be sold or monetized? If yes, non-commercial models (MMS-TTS Bengali) are out.
- Is the GSAP "Prohibited Use" clause acceptable for DocuVideo? Read the full text at gsap.com/standard-license before shipping plugins (the existing GSAP use is already under the same license).

## E. How this file grows

New idea or missing power: one line in `GAPS.md`. Before adding a library, check the Fit rules, move its row from NOT VERIFIED to VERIFIED with the source, then make it a batch.
