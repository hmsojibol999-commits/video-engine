# HANDOFF

Start here: `RULES.md` (how to work), then `CAPABILITIES.md` (what the tools can do) and `GAPS.md` (what is missing).

## Flow

Phone (Claude) -> Cloudflare Worker `video-generator` -> GitHub Actions -> GitHub Release.

## Branches

- `dev`: all work happens here. CI runs on every push.
- `main`: live, auto-deploys to Cloudflare. The tools refuse to write to it; only `ship` merges into it, after the CI job passes.
- `claude-state`: saved project progress.
- `backup/pre-docuvideo`: archive of the old Puppeteer engine (render.mjs, mux.mjs, tts.py, template.html). Do not delete.

The lock is in the tools, not in GitHub itself: the repository owner can still edit `main` on the GitHub website.

## Testing and QC

See `TESTING.md`. Skill `make-video` (list_toolbox) is the single-command flow; it uses `render_html`, no new tool.

## Videos

- `render_html` (HTML animation, edge-tts). English voices by default, Bangla optional. Templates are in `examples/`.
- Token-saving (engine-v2): `render_html` accepts `html_path` (+ optional in-memory `edits`) so HTML is never resent; save edits with `repo_commit` edits. `wait_render(job_id)` waits server-side up to 55 s (default 55; use instead of polling `check_render`). `make_image` has `preview:false` (url only). Optional helpers `FX.stagger` and `FX.bars` in `scripts/toolbox.js`. Custom HTML is still always allowed; helpers are optional.
- `make_video` (stock footage from Pixabay, Kokoro voice, Remotion).
- Engine v3 (project `engine-fx-upgrade`): `FX.lineChart`, `FX.pie`, `FX.donut`, `FX.parallax`, `FX.snow`, `FX.fire`, `FX.smoke`, `FX.flip`, `FX.chroma`, `FX.motionBlur`, `FX.morph` in `scripts/toolbox.js`, documented in `cloudflare/toolbox-doc.ts`. Proof: Test Video 2 (see project log).

## Sharded render: what keeps it fast (`render-html-sharded.yml`)

- CRF 18, 2.5 s frame chunks so every runner core works.
- The plan job runs without the render container.
- One voice shard: the timeline job speaks the lines. One frame shard (up to 10 s): it also renders and joins.
- `render_stages.py cached K` installs the voice stack only when a line is not in the cache.
- The workflow sets `REPORT_V2=1` and `MEDIA_CHECK=1`: `scripts/release_notes.py` adds engine, HTML ref and a warn-only CHECK line to the release notes.
- Kaggle GPU rendering (tasks 7-8) is paused; nothing uses the GPU.

## Workbench (2026-12-13)

- `screenshot`: url or repo HTML to jpg (`screenshot.yml` + `scripts/screenshot.py`).
- `find_asset`: icons, CC0 photos, Poly Haven assets (`cloudflare/asset-tool.ts`).
- Websites: put files in `projects/<name>/`, then `ship`; `pages.yml` publishes them (public).
- Blender and background removal run on demand in `run_command` (see `CAPABILITIES.md`; `scripts/blender_demo.py`, `scripts/remove_bg.py`).
- Render image: `docker/render/Dockerfile`, built by `build-render-image.yml` (`:dev` and `:latest`); sharded render, screenshot and analyze-media use `:dev` when the workflow runs on a non-main branch; jobs install the slow way if the image is missing. `:dev` is rebuilt only when `docker/render/**` or the build workflow changes on dev.
- `command_result` takes `grep`/`tail`/`head`; `render_html` takes `engine_ref`.

## Audio/video check (project `audio-video-analysis`)

`analyze_media` (`cloudflare/analyze-tool.ts`, flow in `src/analyze-flow.ts`) starts `analyze-media.yml` (`scripts/analyze_job.py`: measurements in `scripts/analyze_media.py`, voice in `voice_measures.py`, sound tags in `sound_events.py`). Accuracy test: `scripts/accuracy_run.py <dir>` then `node scripts/accuracy_score.mjs <dir>`. Test switch: end an `analyze_media` url with `#nocf` (curl ignores the fragment) and the Cloudflare call is replaced by a fake quota error, so the faster-whisper fallback runs and the report names it. Rule (in server INSTRUCTIONS): after any audio/video render, run `analyze_media` with the full 32-hex job_id before delivering; report only what it measured. Modes: zoom (`start`/`end`), compare (`before`). Limits: 20 min file, 8 min compare. Progress and what is not shipped yet: `project_resume`.

## Token budget (keep Claude's limit for thinking, not plumbing)

The tool definitions are sent to Claude in every chat, so they must stay small. `src/__tests__/budget.test.ts` fails CI when:

- the tool text (descriptions + input schemas in `cloudflare/*.ts`) grows past its budget,
- `INSTRUCTIONS` grows past its budget,
- a `z.enum` has more than 12 values or uses a named list,
- a sound name in `SFX_NAMES` is missing from `cloudflare/toolbox-doc.ts` (the list Claude reads via `list_toolbox`).

Sound names and voices are validated on the server (`cloudflare/htmlspec.ts`), not as schema enums. A new tool: keep its description short, put long guidance in `list_toolbox`, and only raise the budget on purpose.

Call-saving: `repo_commit` with `check:true` commits and runs typecheck+build+test in one call. Use `check` / `ship` / `project_checkpoint` as before.

Project memory (`project_start` saves stage `planning`, work starts after the user's yes with status `active`; `project_checkpoint` / `project_resume`): every project keeps three parts, shown as sections by `project_resume`: PLAN (goal + ordered task list), PROGRESS (each task done / doing / todo / blocked) and SESSION NOTES (the important points of the chat with the user that the tasks do not hold). Session notes are sent with each checkpoint and REPLACE the old ones, so a new session always starts from the latest chat context without a growing transcript.

Working order (also in the server instructions): do all non-render work and every test the agent can run itself first; do the real render only as the last step; for a render that takes 2-3 minutes or more start `render_html` once, do not wait or poll, hand the user the job_id and continue when they say the render is finished; a small render that finishes within about 1 minute may be waited on.

Not done on purpose: a template/JSON video builder (it would make videos look alike) and cutting the quality rules in the toolbox/agent prompt.

## Edit jobs (project video-editor-engine)

- `edit-media.yml` -> `scripts/edit_job.py`: modes probe, transcribe, render. Render payload may carry `pre` steps (parallax, edit, join, overlay) that make clips before the plan; the format is in the docstring of `edit_job.py`. Claude starts these jobs with the `edit_media` tool (`cloudflare/edit-tool.ts`); its guide is `list_toolbox` topic `skill:video-editing`.

- Media in and out (project media-io-and-briefing): `edit_media` action `import` {url: Drive link, name} downloads into a private draft; mode `share` makes a PUBLIC release + tap link (ask Sajib first; remove with action delete, media_id share-...); `result` waits up to 50 s itself (call again if in_progress). The final render is capped at 20 Mbps (GitHub asset limit 2 GiB). Frame sheets include effect and transition middles.
- Captions: `texts` and `subs` lines with Bangla and English letters are drawn by Chromium (`caption_pngs` in `scripts/edit_run.py`, one browser start), all other lines by drawtext.
- `POWERS.md` is shown by `project_resume` (first 2600 chars): keep it short.

## Capabilities
Read `CAPABILITIES.md` first. Section A lists only what a real test proved, so do not re-test it. Add a line there only after a test; failures and guesses go in section C.

## If a session ends mid-task (limit reached, new agent)

1. Call `project_resume`. Read SESSION NOTES, NEXT and any `doing` task first.
2. If it shows `Changed since last checkpoint` or `auto:` log lines, the last agent stopped before saving. Read those files, run `check`, then checkpoint them (done or doing) before new work. Never redo what the commits already hold.
3. Before each task: checkpoint it as `doing` with the exact files and the next step. After it: checkpoint `done`. Then at most one small step is ever lost.
4. `autoLog` writes a line for `repo_commit`, `gh_commit`, `ship`, `gh_run_workflow`, `run_command` and `render_html` (with the job_id), so even unsaved work leaves a trail.
5. Keep tasks small: one verifiable step each.
6. Limit-safety v2 (task 21, 2026-12-15): `RULES.md` 3c. Commit each file at once (`WIP:` prefix when unfinished), checkpoint `doing` with files + next step before a task, one-line `note` after each step. Look for `WIP:` commits in the repo log on resume.

## Memory layers (project memory-upgrade, 2026-12-13)

- Layer 1 PROFILE: `PROFILE.md` on dev (falls back to main). `project_resume` prints it first (first 2500 chars), also when no project is active; then it points to `WAITING.md`.
- Layer 2 PROJECT: state JSON on branch `claude-state` now has `plan` (set by `project_start`) and `report` (set by `project_checkpoint`, replaced each time). `project_resume` shows both.
- Layer 3 SESSION: `session_notes`, unchanged (replaced at every checkpoint).
- `WAITING.md`: planned projects, not started. `GAPS.md`: missing tools/features (sure future projects). `WEAK_POINTS.md`: Claude's own weaknesses noticed while working; not projects, the user fills them slowly.
- Two project kinds (normal, new-repo) and the checkpoint rhythm are in `RULES.md` 0, 3 and 3a.
- Tool text and INSTRUCTIONS stay small; INSTRUCTIONS only points to these files.

## Toolbox growth loop (project all-in-one-toolbox)

- Vision and rules for new libraries: `GOAL.md`. Candidates and priority batches: `LIBRARY_MAP.md`. Missing powers: `GAPS.md`.
- Flow: a gap or idea becomes one line in `GAPS.md` -> check the Fit rules and verify the library in `LIBRARY_MAP.md` -> the user picks a batch -> add an `FX.<name>` wrapper (lazy-loaded from the libs manifest), one doc line in `LIBS_DOC` (read with `list_toolbox({topic:'libs'})`), one test in `scripts/test_toolbox_libs.py`, a real render preview, then checkpoint.
- Batch 1 (Lottie, GSAP SplitText/DrawSVG, gl-transitions) is the working example: `examples/libs-test.html`.

## Skills library (project skills-addition)

- Skills live in the MCP, not in the Claude app (the user switches accounts). Design and rules: `SKILLS_ARCHITECTURE.md`; code: `cloudflare/skills.ts`; test: `src/__tests__/skills.test.ts`.
- Read with `list_toolbox({topic:'skills'})` (index) and `list_toolbox({topic:'skill:<name>'})` (one skill). Only read a skill when it fits the task.
- A skill must hold something Claude cannot know alone about this engine. Measure with and without; drop what does not help.

## Live preview page removed (task 47, 2026-12-16)

- The phone page /live/<token> (LiveHub, live.ts, live-page.ts, live-core.ts) was deleted at Sajib's request. Wrangler migration v3 deletes the LiveHub class (its stored event list goes with it). project_resume no longer prints a LIVE LINK. Page previews stay: render_html preview and screenshot.

## Secrets

- Cloudflare: `GH_TOKEN`, `MCP_API_KEY`
- GitHub Actions: `PIXABAY_API_KEY`

Setup details are in `SETUP.md`.
