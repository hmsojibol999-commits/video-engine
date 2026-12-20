# FINAL PLAN: project engine-final (written 2026-12-16; PLAN ONLY, no code yet)

How to read: a new agent reads `project_resume` (plan, NEXT, session notes) and, once built, `AGENT_CARD.md`. Then ONLY the stage named in NEXT: `repo_search '^## STAGE'` and `repo_read` that range. Do not read this whole file every session.
Start coding only after Sajib says start/shuru (then `project_checkpoint` name engine-final status active).

## 0. Rules of this project

- NO QUESTIONS. An open choice: take the default written here, note it in `decision`, go on. Stop and ask only for: money or credit card, deleting the user's data, a public link, GPU/Kaggle/paid service.
- 'continue project mcp' from Sajib = `project_resume`, follow NEXT, go non-stop until the limit ends. A new session repeats this.
- SHIP IS NON-BLOCKING: when a ship set is ready and CI is green, ask ONE short line ('ship?') and keep working. After a ship tell him to refresh the connector.
- NO DUPLICATES: before a task, `repo_search` its name and read the CAPABILITIES A line. If a test is recorded there, skip. Never redo committed work; recovery per RULES.md 1 and 3c.
- LIGHT first, HEAVY last. LIGHT = unit tests, `check`, audio-only `run_command` (a few minutes), stills or preview of about 2 min or less. HEAVY = sharded render, a full video, a long voice job (Chatterbox measure took 20+ min). HEAVY only in stage 6, ONE batch.
- Long job: checkpoint first (exact files, job id, next step), start once, do not poll, go on with other light work.
- English first. Bangla voice is postponed: do not bring it up. Free and open only, own code, no credit card, no Kaggle, no GPU (Sajib 12-16).
- Checkpoint per meaningful chunk (about 70% of one go), always with name `engine-final` and with full `session_notes`.
- Own weak point noticed: one line in WEAK_POINTS.md in the same turn. A missing tool or power: one line in GAPS.md. Do not build either unless it is a task here.

## 1. Map: where every old item went (so nothing is done twice)

| Source | Item | Where now |
|---|---|---|
| engine-sounds 1-5 | audit, test set, DSP ear, onset ear, emotion ear | DONE (see CAPABILITIES / ENGINE_SOUNDS_LOG.md) |
| engine-sounds 6 | naturalness ear | task 10 |
| engine-sounds 7 | one ear report | task 11 |
| engine-sounds 8 | mix chain | task 15 |
| engine-sounds 9 | voice styles | task 16 |
| engine-sounds 10 | live voice lines longer | task 17 |
| engine-sounds 11 (doing) | English voice test; Chatterbox measure job 71f8530e | task 1 (result) + task 12 |
| engine-sounds 12 | Bangla voice | POSTPONED |
| engine-sounds 13 | music + sfx | task 18 |
| engine-sounds 14 | A/B pack | task 30 |
| engine-sounds 15 | docs, ship | tasks 33-35 |
| engine-foundation 1 | Chatterbox fallback/retry | task 13 |
| engine-foundation 2 | engine commit + HTML ref in report | task 14 |
| engine-foundation 3 | small list_toolbox parts | task 6 |
| engine-foundation 4 | media check before release | task 14 |
| engine-foundation later | deterministic frame test, job state, private delivery, LICENSE | leftovers (task 35) |
| mcp-gateway | outside MCP servers | tasks 19-21 |
| engine-detail-upgrade references | pixelfx, video-shotcraft, lemo-opuscar | tasks 22-23 |
| english-shorts-style-upgrade | Ep01 remake | task 29 |
| voice-research | own voice | folded into task 12 as research only; training stays WAITING (needs GPU) |
| later-upload-and-web-testing | VOICE page test | task 27 (Drive link part already done, CAPABILITIES A6) |
| skills-addition, capcut-upgrade | marked STARTED | task 2 (verify) |
| Kaggle GPU rendering | | DROPPED |
| GAPS.md | open lines | tasks 5, 25, 26, 27; the rest stay GAPS |
| WEAK_POINTS.md | 17 lines | guards (section 4) + skill weak-points-guard |

Already done, do not redo: engine-polish, engine-emotion-and-range (characters, world, camera, mood music, emotion sfx, grades, QC), engine-detail-upgrade core (A9), capcut powers (A7), media-io (A6), live-preview (A8).

## 2. Token architecture (the engine works, the agent thinks)

1. Session start costs: `project_resume` + `AGENT_CARD.md` only. CAPABILITIES gets an INDEX; details by `repo_search` or a line range.
2. Tool text: no new tool unless it replaces two or more calls. `budget.test.ts` stays green. Long guidance lives in `list_toolbox` topics (small parts, task 6) and docs.
3. Ready-made PLUMBING in the engine, no creativity needed: word times for captions and lip sync, caption safe area, sfx timing, mix chain, QC, render report, sound presets. The CREATIVE look stays free: earlier decision 'no template/JSON video builder' still holds (videos must not look alike).
4. One-command pipelines: render + analyze + sheet + scan in ONE `run_command` (mount CLAUDE_OUT). `repo_read` up to 10 files per call, line ranges, `repo_commit check:true`.
5. Short tool replies: summary + ids; full logs only via grep/tail.
6. `NEXT` always names the exact file and the next step, so the next session does not re-read.
7. Short answers to Sajib (PROFILE): answer first, no filler.

## 3. Skills as thinking boosters (list_toolbox, in cloudflare/skills.ts; keep each short)

- `think-first`: (1) is it done? search CAPABILITIES + commits; (2) which weak-point guard applies; (3) smallest verifiable step; (4) baseline first, then the pass rule; (5) LIGHT or HEAVY; (6) what goes into NEXT.
- `agent-efficiency`: batch reads, ranges, one-command pipelines, `check:true`, no polling, short replies.
- `weak-points-guard`: the guard list of section 4.
- Batch 2 (stage 4): `voice-direction`, `sound-direction`, `video-direction`, `english-shorts` update.
- GROWTH LOOP: while working, when a task shows that a skill would help the next tasks, add that skill in the same commit (short, budget stays green). Do not wait for a separate task.

## 4. Weak points become guards

| Weak point (WEAK_POINTS.md) | Guard |
|---|---|
| broke a .py with a bad edit; check does not compile Python | `preflight.py` runs py_compile on changed .py; also `bash -n` on .sh |
| test file not in package.json list, so it never ran | preflight compares test files with the list; confirm the count went up |
| zero-padded or short job ids | take the full 32-hex id from the reply; preflight regex |
| long job failed on a missing import | first step of a long command: import check with `set -e` |
| pass rule written before measuring the baseline | skill think-first: baseline first |
| render and QC in two commands (file lost) | ONE command, `-v "$CLAUDE_OUT":/o` |
| wrong old text in an edit; anchor lost | copy exact old text from a fresh read; keep the anchor in `new`; read the diff |
| tiny checkpoints | medium chunks (RULES 3) |
| canvas size forgotten (1920x1080 default) | pass width/height for 9:16 pages; check DURATION and seek exist |
| unknown tools in a new chat | AGENT_CARD.md lists the tool_search names |

## STAGE 0 - Recover (tasks 1-2, light)

- Task 1. `project_resume` showed 3 commits since the last checkpoint (WAITING.md only: a723c51, 94e812f, 60580cd). Nothing to verify except reading; checkpoint them.
- Chatterbox measure: job 71f8530e1005461d80031f56b73bd0a3 (started 12-16 ~09:02). `command_result` with grep for the result lines. The log lives about one hour, so it may be gone: then read `ENGINE_SOUNDS_LOG.md`. Rerun only if the numbers are missing, ONE command, first line an import check with `set -e` (a first run failed on missing playwright). Save numbers into ENGINE_SOUNDS_LOG.md and checkpoint.
- Task 2. `project_resume name=skills-addition` and `name=capcut-upgrade`. CAPABILITIES A7 says capcut tests passed 19/19 and are wired in; real-phone tests are pending (needs Sajib). If every task of a project is done: mark it done and update its STARTED line in WAITING (the line itself says to remove it when done). Real-clip tests go to 'needs Sajib'.
- Pass: Chatterbox numbers saved; both projects have a clear status.

## STAGE 1 - Foundation, render-free (tasks 3-9, light)

- Task 3. `AGENT_CARD.md` (40 lines at most): who Sajib is and how to answer (3 lines); start = resume only; no-questions rule; limit safety (RULES 3c in 5 lines); weak-point guards (section 4); tool_search names (POWERS.md section 1); ship rule (last commit via `repo_commit`, non-blocking); where details live. Then shorten the server INSTRUCTIONS line that lists 7 files to point at AGENT_CARD.md (must not grow, `budget.test.ts`; takes effect after ship and connector refresh). RULES.md gets one line pointing to it. Do not rewrite old RULES text.
- Task 4. `scripts/preflight.py` with a test: py_compile every changed .py; `bash -n` every changed .sh; every `src/__tests__/*.test.ts` is in the package.json test list; job id regex `^[0-9a-f]{32}$`. Prove it on planted faults (bad syntax, unlisted test, short id). Use before each commit that touches code. Likely wired as `run_command` one-liner and noted in AGENT_CARD.
- Task 5. CI: a Python job in `.github/workflows/ci.yml` (repo_commit can write workflows, CAPABILITIES A1). The test list sits in a file (for example `scripts/ci_python_tests.txt`) and holds only tests that need numpy and nothing else (known candidates, verify each: mood_music, sfx_emotion, layout_scan, script_check, asset_manifest, storyboard, download_guard). No ffmpeg, Chromium, rembg or torch tests. The lottie box test that fails on main (GAPS 12-16): find the cause; fix, or label it a known failure with the reason; never hide it. CI must stay green.
- Task 6. `list_toolbox`: today a topic returns a very large guide (19.5k chars, engine-foundation 3). Split into small topic parts; the default call returns a short index. Measure characters before and after with real calls; add a unit test. Tool descriptions do not grow.
- Task 7. CAPABILITIES.md: add a 25-line INDEX at the top: A1 repo/runner, A2 assets/Pages/screenshots, A3 render image, A4 analyze, A5 edit engine/fx, A6 media in/out, A7 capcut, A8 live preview, A9-A15 detail/emotion powers, A16 QC, A17 polish, B, C, PENDING. Keep every old line unchanged.
- Task 8. Skills batch 1 (section 3). Check `budget.test` and `check` PASS.
- Task 9. Ship #1: all Stage 1 work is render-free. `check`, last commit via `repo_commit` so CI runs, wait for CI success, ask Sajib one line, then `ship`; tell him to refresh the connector. Keep working while waiting. Not verified: that the shortened INSTRUCTIONS works live (needs ship + refresh).
- Pass: preflight proven on planted faults; CI shows the Python job; list_toolbox default is small; budget green.

## STAGE 2 - Sounds (tasks 10-18, English only, CPU only, audio-only tests, dev only)

Flag rule: anything that changes the render path (mix chain, report, release check, voice fallback) lands on dev behind a flag or param that is OFF by default. A pure failure-path (retry after a failure) may be ON after unit tests, because it acts only after a failure. Flags are flipped in stage 6/7 after live proof.

- Task 10. Naturalness ear: an open MOS predictor (for example UTMOS; verify the model-card licence and that it runs on the 4-CPU runner in a few minutes; otherwise record a GAP and use labelled DSP proxies marked UNSURE). Measure on the existing labelled test set plus deliberately damaged copies (clipped, noisy, pitch-wrong): does the score rank them right? Report the measured accuracy and what it cannot say. Never claim 90 percent without measuring.
- Task 11. `scripts/ear_report.py`: one run gives per-line loudness, pitch, pace, short-term LUFS jumps, sfx/music onset timing, emotion, naturalness, each with its measured accuracy and an UNSURE label below 90 percent. Decide whether `analyze_media` takes it: only if `budget.test.ts` stays green; else it stays a `run_command` script plus skill text.
- Task 12. English voice. Known: Chatterbox MIT; Fish S2 and Breeze TTS 2 non-commercial (rejected); Orpheus, Qwen3 TTS, Step Audio EditX: verify on model cards and CPU speed (a GPU-only model is rejected, no Kaggle). Also test Chatterbox settings (exaggeration, cfg, rate) and Kokoro (already in make_video; verify licence and speed). Compare with the ear report (emotion, naturalness, pace) and seconds of CPU per second of audio. Result: ONE default English voice + a fallback list, written into ENGINE_SOUNDS_LOG.md. Own-voice training (voice-research) stays WAITING (needs GPU); only a research note here.
- Task 13. Fallback: in the sharded voice stage, if the Chatterbox line fails: retry once, then fall back to the fallback voice, and print one visible line in the report. Unit test with a fake failing synthesizer; one CPU test. Live proof in stage 6.
- Task 14. Render report gets the engine commit sha and the HTML ref/path (foundation 2). Media check before the release is published (foundation 4): run the analysis, add a CHECK line to the release; warn-only first (flag OFF); never block a release in this task. Unit tests. Live proof in stage 6.
- Task 15. Mix chain in `render_html.py` (flag `MIX_V2` OFF): high-pass, EQ, compressor, de-esser (ffmpeg has `deesser`), per-line level match, music ducking (already `sidechaincompress`; keep), final -16 LUFS. Measure the BASELINE first (CAPABILITIES: whisper -4.8 dB becomes -2.5 dB after the mix, i.e. the mix flattens styles), then write the pass rule from it. Audio-only run on the render image: before/after per-line spread, short-term jumps, true peak. Do not judge ducking from whole-file loudness (CAPABILITIES A5).
- Task 16. Voice styles: whisper quieter and breathy, sad and angry distinct. edge voices carry only rate/pitch/volume, and all 18 edge lines were heard as neutral by the emotion check; Chatterbox has more levers. Verify with measured pitch/level/pace differences and the emotion ear on Chatterbox lines. If edge cannot do it, say so (honest result) and keep the fallback simple.
- Task 17. Why live voice lines are longer than the local render: compare per-line durations (sharded vs local), check rate, model, cache and trimming; fix or document. Known: analyze_media job ed0c6435dedd47df9a532d3a13ffdf7f is stuck (do not rely on it).
- Task 18. Music and sfx: only CC0 or own code (numpy). Layering, reverb (ffmpeg `aecho` or similar), onset test with librosa. Note: the 'wrong' sfx 0.18 s is its peak, not lag (already explained). Chatterbox has no laugh/sigh: use `sigh` and other sfx from `sfx_library.py`. Ready-made sound presets (a name that sets mix, ducking and music level) so the agent does not tune by hand. Page `window.SFX` already plays sfx: do not also pass sfx to `render_html`.
- Pass: each task writes numbers into ENGINE_SOUNDS_LOG.md (append) and is checkpointed; tests listed in package.json or the CI python list.

## STAGE 3 - mcp-gateway (tasks 19-21, light)

Why: free Claude allows one custom connector; DocuVideo calls outside remote MCP servers for Sajib. From WAITING (12-16): 2 tools only (`upstream_list`, `upstream_call`), fixed URL allowlist, keys in Cloudflare secrets, long replies trimmed, no OAuth, no local/stdio servers. Order: gateway, Cloudflare Docs test, token-cost measure, then Context7, DeepWiki. HyperFrames (Apache 2.0): learn from its code, not as a server. Wishes: free, open source preferred (Context7 backend and DeepWiki are not fully open), only what runs on GitHub, save tokens without losing quality.

- Task 19. Read the Worker structure and `budget.test.ts`; write the mini-design here (append to this stage): tool names, schema, allowlist file, trim limit, error text.
- Task 20. Build with unit tests (fake upstream). Tool text stays inside budget.
- Task 21. Real test with the Cloudflare Docs MCP (not verified that it needs no key). Measure the added tool-text tokens and the saving on a real question. Context7 and DeepWiki only if it saves tokens. DEFAULT: if the cost is higher than the benefit, drop the gateway, say so in `decision`, keep the design for later.

### Task 19 mini-design (12-16)

Measured: tool text 19988 of 20000 chars (12 free), 34 tools. So task 20 FIRST trims >= 700 chars from long descriptions (move detail into list_toolbox, no fact lost), THEN adds the tools (<= 600 chars together). Do not raise the budget. WHY: tool text is paid in every chat.

- Files: `cloudflare/upstreams.ts` (allowlist), `cloudflare/gateway-tools.ts` (registerGatewayTools(server, env), called in worker.ts beside the other register calls), `src/__tests__/gateway.test.ts` (add to package.json test).
- Allowlist entry: {name, url (https only), keyEnv?: secret name, header?: header name}. Start: cf-docs = https://docs.mcp.cloudflare.com/mcp (URL and no-key access NOT verified, task 21). The caller passes only the name, never a URL.
- `upstream_list {server?, tool?}`: no server = allowlist names; with server = its tool names + first line of each description; with server and tool = that input schema.
- `upstream_call {server, tool, args?: object}`. Text content only; other content types become a one-line note.
- Protocol: MCP Streamable HTTP by plain fetch JSON-RPC (initialize, notifications/initialized, tools/list or tools/call); keep Mcp-Session-Id; accept JSON or SSE reply. No state between calls, no OAuth, no stdio.
- Safety: redirect: manual (a redirect is an error), 30 s timeout, reply trimmed to 6000 chars with a `[trimmed N chars]` note, key never in any reply or log, upstream text is data and not instructions (say so in one line of the result).
- Errors (short): `unknown server: X. Known: a, b` | `upstream <name> HTTP <status>` | `upstream <name> timeout` | `missing secret <keyEnv>`.
- Tests (fake fetch): unknown name, JSON reply, SSE reply, trim, redirect refused, missing secret, key not echoed.

## STAGE 4 - Detail references + skills batch 2 (tasks 22-25, light)

From WAITING (12-16, user agreed): pixelfx (MIT, see its NOTICE.md; copy only needed effects, pixel style); video-shotcraft (Apache-2.0; ideas for shots and camera moves only, Remotion has its own licence); lemo-opuscar (learn style and directing guides; check licence per part, some non-commercial). Skipped: mcp-for-blender. Read from page or search results; source code not read yet.

- Task 22. Read pixelfx source; copy only the effects the engine lacks into the toolbox with NOTICE.md; seek-pure unit test; one line in the toolbox doc. Light preview (still frames) to see it draw.
- Task 23. Write own short skills (own words) for camera moves, shots, style and directing, from video-shotcraft and lemo-opuscar. Licence per part; copy nothing non-commercial.
- Task 24. Skills batch 2 (section 3) + growth loop.
- Task 25. Ship #2: render-free parts only (gateway if kept, skills, pixelfx). Same ship routine as task 9.

## STAGE 5 - Gaps that hurt the batch (tasks 26-28, light)

- Task 26. No tool shows a render's run time (GAPS 12-13, 12-15). Show start/end and step times, in `actions` or a small script. Keep tool text small.
- Task 27. `analyze_media` cannot check a clip that stays in a private draft (needs a job id or public url) and the image lacks `ai_edge_litert`, so no sound tags (GAPS 12-14). Option A: add the module to the render image; option B: skip sound tags for drafts and say so. DEFAULT: B if A is not quick.
- Task 28. `screenshot` cannot check a page that needs VOICE (GAPS 12-13). Inject a stub VOICE for screenshots. Phone-file path (later-upload-and-web-testing): only if cheap, otherwise leave in WAITING.
- Not here: Cloudflare neurons left (needs a Cloudflare API token from Sajib), `make_image` same face (no seed), NSFW false refusals (no fix possible; use SVG characters, rephrase), layout-scan 'Test' false positive (kept on purpose).

## STAGE 6 - HEAVY batch (tasks 29-32; ONE time, at the end)

- Task 29. Plan the batch: list every render needed (Ep01 remake, A/B pack, live proof of flags), checkpoint, then run. Each video is ONE `run_command`: render + `analyze_media`/ear report + frame sheet + motion scan, `-v "$CLAUDE_OUT":/o`. Long render (2-3 minutes or more): start once, give Sajib the job id, stop polling. After any render run `analyze_media` with the full 32-hex id; report only what it measured.
- T29 BATCH LIST (written 12-16, before any heavy run). Light code FIRST, no render: (a) wire `sound_presets` into render_html behind flag SOUND_PRESET (OFF, name -> music_volume/duck/sfx_gain/reverb); (b) build the Ep01 remake HTML and check it by screenshot only (task 30). Then ONE batch, audio-only runs before the video: R1 T15 MIX_V2 on/off, per-line spread, short-term jumps, true peak (old job d94f60f0e1d04c97a21bffdc8129960d was interrupted, rerun only); R2 T16 STYLE_FX ear check on Chatterbox whisper/sad/angry lines; R3 T18 presets on a short fixed line set, onset + level numbers; R4 T31 A/B pack (same lines, old vs new mix/voice) for Sajib; R5 T32 proof: report engine sha + HTML ref, media CHECK line, Chatterbox fallback with one forced failure, STABLE_SEED=1 in the workflow env; R6 T30 Ep01 remake full video LAST (long: start once, give the job id, stop polling), then analyze_media with the full 32-hex id. Each run is ONE run_command, -v "$CLAUDE_OUT":/o. Flags flip ON only for what passed.
- Task 30. Ep01 remake (english-shorts-style-upgrade). Feedback on Ep01 v1 (job c4de836d387b4782ab2b5ca149bacf0a, examples/en-short-ep01-discuss-about.html): cartoon characters and examples loved; wants it more advanced and sharper and the PEOPLE in the examples more attractive. Plan: 2 people talking in the rule scene (wrong sentence = red X in one speech bubble, right = green tick in the other), better character images (SVG `FX.character` pack; AI `make_image` does not keep one face), bigger bolder text, more motion (slide-ins, typing bubbles, pop marks, confetti). Keep: dark ink style, 7 scenes, about 54 s, 1080x1920, music_volume 0.2, chatterbox rate -5. Safe area: bottom y<=1594, top >=192, captions at 1360. DEFAULT: Ep01 first; Ep02 later (assumption).
- Task 31. A/B sound pack: the same lines in two versions (old vs new mix/voice). Sajib picks by ear; record the picks in ENGINE_SOUNDS_LOG.md.
- Task 32. Live proof of every flagged change: report has engine commit + HTML ref; media check line appears; Chatterbox fallback (force one failure on purpose); new mix measured by the ear report. Fix what fails. Flip a flag ON only for what passed; anything unproven stays OFF and goes to GAPS.

## STAGE 7 - Finish (tasks 33-35)

- Task 33. Docs true: CAPABILITIES (only tested lines, with how and when), GAPS, HANDOFF, TESTING, WAITING (remove done lines, keep Sajib's own lines unless the project is finished), WEAK_POINTS.
- Task 34. `check`, last commit via `repo_commit`, CI green, Ship #3, tell Sajib to refresh the connector. Not verified until he refreshes and a live call works.
- Task 35. Final report (done, left, verified, not verified); mark engine-final done. Leftovers to WAITING: Ep02, Bangla voice, own-voice training (GPU), deterministic frame test, persistent job state, private delivery, LICENSE file.

## Needs Sajib (never blocking)

- Listen to the A/B pack and pick.
- Say 'ship' (one word) and refresh the connector after each ship.
- Real phone clips for the capcut pending tests (CAPABILITIES PENDING_REAL_TESTS).
- Optional: a Cloudflare API token + account id as Worker secrets, so neurons left can be shown (GAPS 12-13).

## Defaults chosen here (change only if Sajib says)

- Ep01 before Ep02. Gateway dropped if it costs more tokens than it saves. Flags OFF until proven. Ships: #1 after stage 1, #2 after stage 4, #3 at the end. Bangla voice postponed. voice-research = research note only.
