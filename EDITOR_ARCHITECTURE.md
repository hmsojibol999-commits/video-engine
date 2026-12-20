# EDITOR_ARCHITECTURE (project video-editor-engine)

Status: design v1, 2026-12-14. Nothing here is built unless a line says TESTED. Update this file as tasks finish.

## Goal

Sajib uploads his own photos/videos and tells Claude what to edit. Claude is the brain (writes an edit plan). The engine is the hands (ffmpeg, Chromium overlays, Whisper). Result is a CapCut / After Effects / Alight Motion style edit, with a low-res preview first and the final render after approval.

## Flow

1. UPLOAD: phone file -> private storage (see Upload below).
2. PROBE: a runner job reads the file and writes a SMALL summary: duration, size, fps, audio yes/no, loudness, scene cuts, a few low-res key frames, transcript with word times. Claude reads only this summary (never raw video).
3. PLAN: Claude writes the edit plan (timeline JSON, below).
4. RUN: the executor turns the plan into ffmpeg steps (cut, join, speed, crop/zoom, resize, color, audio mix) and, in Phase 2, composites transparent HTML overlays.
5. PREVIEW: low-res render, then `analyze_media` to check it.
6. FEEDBACK: Sajib says what to change; Claude edits ONLY that part of the plan; re-run; then the final render.

## What already exists (do not rebuild)

- ffmpeg 6.1.1, fonts (Noto etc.), Chromium, numpy, pillow in the render image (`docker/render/Dockerfile`). Verified in CAPABILITIES.md.
- `analyze_media`: takes an https url (up to 400 MB, 20 min), measures, makes frame images, Cloudflare Whisper transcript with a faster-whisper fallback (`scripts/analyze_job.py`, `scripts/analyze_media.py`).
- `render_html`: HTML animation -> frames -> mp4 with voice, SFX, music (`scripts/render_html.py`). Chunked, 4 workers. Output is opaque mp4 (no alpha yet).
- `run_command` + `command_result`: any bash on a runner, including the render image. NOTE: the exec workflow gives the command NO GitHub token (env has only CMD, TMO, CLAUDE_OUT).
- Toolbox: GSAP SplitText/DrawSVG, Lottie, gl-transitions (`scripts/fx-transitions.js`), rembg background removal (`scripts/remove_bg.py`), SFX library (`scripts/sfx_library.py`), `find_asset`.
- Memory/rules: project_* tools, RULES.md.

## What is new

| Part | File (planned) | Phase |
|---|---|---|
| Upload helper (phone side) | `scripts/termux_upload.sh` | 1 |
| Media probe | `scripts/media_probe.py` | 1 |
| Edit plan schema + doc | `cloudflare/toolbox-doc.ts` topic `edit` | 1 |
| Executor (ffmpeg) | `scripts/edit_run.py` | 1 |
| Workflow to run probe/executor on a runner | `.github/workflows/edit-media.yml` | 1 |
| MCP tool(s) `edit_media` (small tool text) | `cloudflare/edit-tool.ts` | 1 |
| Alpha overlay renderer | extend `render_html.py` or new script | 2 |
| Edit motion helpers | `scripts/toolbox.js` | 2 |

Tool text must stay small (`budget.test.ts`): one `edit_media` tool, long guidance in `list_toolbox` topic `edit`.

## Edit plan v1 (DRAFT, final form is task 5)

```json
{"v":1,"fps":30,"size":[1080,1920],
 "media":{"a":"clip1.mp4","p1":"photo1.jpg"},
 "timeline":[
  {"clip":"a","in":2.0,"out":8.5,"speed":1,"zoom":{"to":1.2,"x":0.5,"y":0.4}},
  {"clip":"p1","dur":3,"motion":"kenburns"}],
 "transition":"crosswarp",
 "text":[{"at":1,"dur":2,"text":"...","style":"kinetic"}],
 "subtitles":{"from":"transcript","lang":"bn"},
 "audio":{"keep":true,"music":"default","sfx":[{"at":1,"name":"whoosh"}]}}
```

Rules: every time is in seconds of the SOURCE (in/out) or of the OUTPUT (at/dur); small and explicit so one part can be changed alone.

## Upload (the hard part)

Problem: a phone file cannot reach the MCP today (GAPS.md). Sajib already uses Termux with a GitHub token stored there (zip-push workflow), so the phone side can send files with curl.

Candidate A (being tested, task 2): Termux uploads the file as an asset of a DRAFT release in `video_generator`. Draft assets need authentication to download, so they should not be public. Runners then read it with their own `github.token`. Limit per asset: 2 GB (GitHub docs; not tested here). Privacy of draft assets: NOT VERIFIED until the task 2 test prints the anonymous result.

Other options, not tested: Cloudflare R2 (may need a payment method; the project rule is no card), a Durable Object upload page (Worker request body limit and storage not verified), a separate private repo (runner `github.token` cannot read other repos; needs a PAT secret = a user step).

Rule: user media is never committed to a branch of the public repo. Delete the draft release after the job.

## Limits and risks

- Claude cannot watch video: summary, key frames and transcript only.
- Runner time: ffmpeg edits are fast; Chromium overlay frames are slow (about 0.5-1 s per frame measured in CAPABILITIES.md).
- Free tier only. No sub-agents.
- Not verified: scene-cut detection in the probe, Bangla Whisper quality (analyze_media is English-first), alpha overlay path, file size limits end to end.

## Phases

1. Upload + probe + basic edit (tasks 2-10). 2. Motion graphics (tasks 11-15). 3. Color grade, speed ramp, presets (later).
