# GAPS (কমতির নোটবুক)

Things that were missing while working. Not tasks yet: the user reads this list later and turns the good ones into projects.
Rule for agents: when a missing tool or feature slows you down, add one short line here (date, what, why it hurts). Do not build it unless the user asks.
These lines are sure future projects. Claude's own weaknesses go to `WEAK_POINTS.md`, not here.

## Found during audio-video-analysis (2026-12-13)

- Cloudflare Workers AI has no tool to show the neurons left today. The 10,000/day free pool is shared by `make_image` and any Whisper use; running out would fail with an error and no warning. Not possible now: the Worker only holds `GH_TOKEN` and `MCP_API_KEY`; reading usage needs a Cloudflare API token with Account Analytics: Read plus the account id as new secrets (user's step; exact GraphQL dataset not verified).
- Cloudflare docs give no maximum request size for whisper-large-v3-turbo (tutorial only chunks audio). The real limit has to be found by a test.
- 2026-12-13: `screenshot` of a video HTML that needs VOICE (e.g. voice-sample.html) fails, because only the render engine injects VOICE; so such pages cannot be checked by screenshot. DONE 2026-12-16 (engine-final T28, 4486dfd, not shipped): screenshot.py injects a STUB voice + toolbox for repo video pages (made-up timings, noted in the report); real speech timing is still only checked in a render.
- Hugging Face downloads run without a token (warning seen on the runner); heavy use may hit rate limits.
- 2026-12-13: `run_command` cannot push `.github/workflows/` changes (commit fails without the reason shown).
- 2026-12-13: no tool to cancel a queued Kaggle kernel.
- 2026-12-13: render job times need a hand-written curl to the GitHub API; `actions` on a finished run does not show step times. DONE 2026-12-16 (engine-final T26, 7ddd78b, not shipped): `actions` with a run id now shows start/end/total and slow steps; live check after ship is not verified.
- 2026-12-13: untested idea: `render_html.py` launches Chromium with default flags; in a small probe the egl/vulkan flags were about 2x faster than swiftshader flags. Compare with the default flags.
- A file on the user's phone cannot reach the MCP (already planned: project `later-upload-and-web-testing`).
- 2026-12-13: after `ship` there is no tool to see when the Cloudflare deploy is live. `project_resume` right after ship (2 tries, about 1 min) still lacked the new PROFILE block, so it could not be verified in the same chat. Hurts: an agent cannot prove a shipped change works.
- 2026-12-13: no seeded (seek-pure) scramble-text block. GSAP ScrambleText uses random letters, so the same t gives different text (test: 'doOX' vs 'doXO'); removed from the manifest. A seeded FX.scramble would fix it.
- 2026-12-13: `run_command` with `commit_message` pushes the commit even when the command exits 1 (a failing test edit was committed, fixed in the next commit).
- 2026-12-14: no helper maps transcript word times (SOURCE seconds) to OUTPUT seconds through the edit cuts for `FX.kinetic`; today the agent must compute it by hand (`edit_run.py` only does it for `subs`). DONE 2026-12-14 (task 22): `edit_run.py --words ... --words-only`.
- 2026-12-14: photo parallax leaves a soft ghost of the subject in the blurred background (no inpainting of the hole behind the cutout). A free inpaint step (for example OpenCV `inpaint` on the cutout mask) would fix it. DONE 2026-12-14 (task 23): smooth fill in `photo_parallax.py`; no texture is rebuilt. rembg is not in the render image: every parallax run installs it (about 40 s).
- 2026-12-14: `gl_join.py` prints `blocked: http://render.local/lib/gsap.js` on every join (transition still rendered, 24 frames); cause not checked. Hurts: noise, and unclear whether a lib is missing.
- 2026-12-14: `analyze_media` tool cannot check an edit result that stays in the private draft (needs a render job_id or public url); local `analyze_media.py` in the render image lacks `ai_edge_litert`, so no sound tags. Hurts: edit results get only measurements, no sound-event check. DONE 2026-12-16 (task 27, option B): no code change. A render already stores `<name>-<kind>-summary.txt` + frames of the result in the private draft (same media_probe as probe), so loudness/silence/cuts are measured locally; sound tags are skipped (no ai_edge_litert) and the result's own words are not transcribed (transcribe reads only source files). analyze_media still takes only job_id/url, by design: public logs and tool text budget. Skill video-editing says so.
- 2026-12-14: run_command fails at 'Publish output' (HTTP 400 Bad Content-Length) when the command prints nothing, although the commit is pushed. Looks like a failed run but is not.
- 2026-12-14: subtitle (subs) font has no Latin glyphs: a line with English words showed boxes, only the Bangla part drew (real clip test t3). Hurts: mixed Bangla+English captions. Texts (drawtext) Bangla drew fine. STOPGAP 2026-12-14 (task 8, 6608184): mixed lines use FreeSans (English draws, Bengali plainer); clean fix = draw the two scripts as separate runs. DONE 2026-12-14 (task 8b, 08fd5f1): Chromium draws mixed lines (font per script); FreeSans stays only as fallback.
- 2026-12-14: skill:video-editing lists fx power without per-type ranges (punch 0.01-0.5, shake 1-80, glitch 1-40); two plan errors came from it. Hurts: wasted jobs.
- 2026-12-15: make_image refused a harmless prompt (teenage boy, arms crossed, confused face) with '8007 NSFW content'; a rephrase worked. Hurts: random failed calls; no way to know which words trigger it. Also no seed: the same prompt text gives a different face each time (task 2 test).
- 2026-12-15 (engine-detail-upgrade task 4): DONE gl_join 'blocked gsap.js': cause = render_html.inject adds a gsap script tag when GSAP_JS is set (always in the render image) but gl_join did not serve lib/gsap.js; fixed (commit 2e67a9a), tested: crosswarp join of 2 test clips ran OK with no 'blocked' line. Seeded scramble: FX.morph(el,t,'',text,{style:'scramble'}) already uses seeded rand(t) (read in code, not render-tested), so no new FX.scramble was built. rembg in render image: DECIDED not to bake it in (every render job pulls the image; the ~40 s pip install only hits rare parallax/rmbg runs; model also downloads on first use). Cartoon people workaround: FX.character SVG pack (find_asset has none, Openverse 403 from the runner).

## Found during media-io-and-briefing (2026-12-14; full list in `MEDIA_IO_PROBLEMS.md`)

- 2026-12-14: no import by link: a big video from the phone has no easy way into the engine (chat attach cannot reach the MCP; GitHub release upload is too many steps). Planned: `edit_media` mode import from a Drive link (task 3).
- 2026-12-14: `edit_media` picks the first draft when two share a tag and cannot see Published media releases; no release-list tool. Hurts: wrong or missing file (task 4).
- 2026-12-14: edit results stay in a private draft: no phone tap link, only Termux or a GitHub login. Hurts: Sajib cannot get the final video easily (task 5).
- 2026-12-14: `edit_media` result has no wait: Sajib must type 'dekho' after each job (task 7).
- 2026-12-14: no powers briefing: every new chat the agent has to find deferred tools by `tool_search` tries. Hurts: tokens and Sajib's patience (task 2, POWERS.md).
- 2026-12-14: edit frame sheet samples fixed times, so shake/glitch windows and crosswarp mid-blend can be missed (task 7).
- 2026-12-15 (engine-detail-upgrade task 6): no tool gives render run duration: `gh_runs` shows only the start minute, `actions` on a finished run shows no step times; the curl-to-API workaround needs `run_command`, which failed 4 times with GitHub 500 (workflow dispatch and release create) while the renders themselves worked. Hurts: the 30 vs 60 fps time could not be measured at first; a later run_command worked and gave the times (see CAPABILITIES A9). Still no tool that shows run duration directly. DONE 2026-12-16 (T26, 7ddd78b, not shipped): see the line above.

## Status notes (2026-12-17, engine-final; old lines kept)

- 'Python tests are not run by CI' (12-16): CI now has a 'Python tests' job (success on c4e261c). rembg / lottie parts of that line not re-checked.
- Render job times (12-13, 12-15): helper added on dev, not shipped.
- `screenshot` of a VOICE page (12-13): stub added on dev (unit test only), not shipped.
- `analyze_media` on private draft edits (12-14): no code by decision; the render keeps its own summary and frames.
- 2026-12-17: Ep01 remake voiceover lines and render args are not saved in a repo file; a preview needs them rebuilt from the HTML header comment.

- Render report engine/HTML lines and media check: on dev, live-tested 2026-12-17 (short render), not shipped.

## Found during engine-emotion-and-range (2026-12-15)

- 2026-12-15: Chatterbox (free model) has no laugh/sigh/breath (tags [laugh]/[sigh] are read as words or noise) and no Bangla; Bangla stays on edge voices (only rate/pitch/volume). Hurts: no crying/laughing voice, Bangla emotion is weak. Speakers are one voice pitch-shifted (not by ear judged).
- 2026-12-16: Python tests are not run by CI (only unit tests in node), so a broken script is found late. rembg is not in the render image; lottie box test fails on main.
- 2026-12-16: ship refused ('No CI result yet for dev') for head cbdc59b and 8b02445: no 'CI dev' run exists for them. VERIFIED 2026-12-16: a commit made with repo_commit (921fe80) started CI; commits pushed by run_command (cbdc59b, 8b02445) did not (likely the runner token does not trigger workflows). Fix for ship: make the last commit with repo_commit. check PASS and require_ci:false did not help; ci.yml has no workflow_dispatch.
- 2026-12-16: layout scan flags the real word 'Test' (diagram step) as a placeholder word (false positive); safe-area warnings on test labels are noise. Hurts: real findings get lost. Decision 2026-12-16: kept on purpose (a lone 'test' label is often a real leftover); not changed.
- 2026-12-16: old example pages are portrait-only (1080x1920): in 16:9 they sit in a narrow left column, in 1:1 the bottom is cut (layout scan flags it, test-short.html previews). Not an engine bug; a page must be built for its size.
- 2026-12-16: retry limit 2 and fps/size fallback line exist only as skill text (cloudflare/skills.ts make-video), no code enforces or tests them. Duplicate guard has unit tests (job-guard.test.ts).
- 2026-12-16: torch.hub.load (tarepan/SpeechMOS) failed once with KeyError 'Authorization': the runner hit the GitHub API rate limit during the fork check; command_result also returned GitHub's rate-limit HTML page once. Fixed with skip_validation=True; log reads can still be rate limited (retry later).
- 2026-12-16: no 'ear' tool for emotion and naturalness: analyze_media measures loudness, pitch, pace, pauses, words, sound tags, but cannot say if a voice line sounds sad/angry/natural; laughter tags weak (1 of 5 clips). Idea (not built, not verified): per-line emotion check with an open model (emotion2vec), naturalness score (MOS predictor), onset check of sfx vs scene events, short-term loudness jumps; calibrate on a small labelled set and report accuracy per check. Hurts: sound quality can only be judged by Sajib's ears.

- 2026-12-17: analyze_media answers "measuring" forever when the Analyze workflow fails (no release is made); it should report the failed run. Seen with run 49974244697.
- 2026-12-17 (T3 test clip): transitions.jpg found the hard cut (5.0 s) but missed a 1 s crossfade (2-3 s) next to strong motion; soft fades there can be missed (threshold not tuned yet).
- 2026-12-17 (black-hole-clock): analyze_media with `script` + job_id gave 'Could not download the preview (404)' while the same job without script worked, so script-compare was not verified; and it reported 'scene changes: 0' - checked 12-17: analyze_media.py counts only hard cuts (ffmpeg scene score > 0.3), so smooth crossfades give 0; not a bug. analyze_media already runs freezedetect/blackdetect. `scripts/ear_report.py` (emotion, naturalness, levels, jumps, sfx onset) exists but is NOT wired into the analyze_media tool; not run on black-hole-clock. No tool judges video smoothness (judder, duplicate frames), only brightness scan + 8-frame strips.

## Status notes (2026-12-18, media-eyes-ears)

- 2026-12-18: the ear is wired: `analyze_media` with `ear: basic` (level, pitch, pace, jumps) or `ear: models` (adds heard= emotion and MOS per line) ran live on black-hole-clock (job 473f3f61...). So the 12-17 line 'ear_report.py is NOT wired' is stale. `models` took about 5 min, `basic` 2-3 min (rough, not timed). Trust lines still say UNSURE: emotion not verified on TTS voices, MOS tested on 18 edge lines, nothing judged by a human ear. Lines are split at pauses over 0.6 s or 12 s, so a video without pauses gives only a few long lines (7 here).
- 2026-12-18: `analyze_media` output now has a 'smoothness' and 'frame timing' line (28.7% repeated frames on black-hole-clock). The 12-17 line 'no tool judges video smoothness' is stale; how accurate it is was not checked.
- 2026-12-18: 'measuring forever' on a failed Analyze run: fixed on dev (62fe19b): the tool now looks for a failed run named 'Analyze <id>' when the wait ends and reports it. Unit tests only (2 new, PASS); not live-tested.
- 2026-12-18: `script` + `job_id` 404 NOT reproduced: the same job with a script worked (29/29 script words matched, second model ran). Cause of the 12-17 404 unknown.
- 2026-12-18: approval prompts: run_command and project_checkpoint asked for approval and timed out once, although Sajib says all tools are always-approved in the connector. Cause not verified. Hurts: work stops when he is away from the phone.
- Still open, not re-checked on 12-18: soft crossfades missed by transitions.jpg (12-17); `ship` refusing when the last commit came from run_command (12-16); Chatterbox has no laugh/sigh and no Bangla (12-15).

## Status notes (2026-12-18, av-intelligence-engine)

- 2026-12-18: no CPU sensor says what a picture MEANS (no CLIP/SigLIP text-image match, no object or face detector). Both need a model download (hundreds of MB) and slow CPU runs; not built. scripts/sensors.py measures colour, brightness, whole-picture shift and OCR only. Meaning comes from Claude looking at the picked frames (scripts/frame_picker.py) or from the optional vision provider (task A5, needs Sajib's OK).
- 2026-12-18: sensors.py zoom and rotation are not measured (a zoom reads as still or UNSURE). OCR on Bangla (ben language file) not verified.
- T6 find_asset in render 2026-12-19: icon (iconify svg) + photo (wikimedia thumb, 1920px) both loaded in a render (job f87a31d0). Once an asset download got HTTP 429 and failed the whole render (job 1f69d370, scripts/render_html.py download(), no retry; source URL unknown; same URLs gave 200 with curl). Idea: retry 3x with a short wait on 429/5xx. Not built.
- T4 detector test 2026-12-19 (job 9ffea604, 6 frames of 1 anime clip): YOLOv8n (6.5MB, ~27ms/frame CPU, install ~45s) found person 2/2 clear ones but missed a 2nd person and mislabelled anime objects (frisbee, kite, airplane); yunet face (232KB, OpenCV) found 2/3 anime faces. Not added to engine. Possible later add: person + face boxes only. pip opencv 5.1.0 has no cv2.CascadeClassifier (pin opencv<5 if Haar/LBP wanted).
- timeline.json: FIXED 2026-12-18 (T2, commit 6776465): render-html-sharded.yml now puts it in the html-video artifact and the release assets (…/releases/download/docuvideo-<job_id>/timeline.json). Verified on draft job 9646ee46 (engine_ref dev). Not verified: old render-html.yml (render_html.py writes no timeline.json); engine_ref main until shipped; check_render does not show the URL (build it from the job_id).
