# CAPABILITIES

## INDEX (find the heading with repo_search, then read only that range)

- Repo, runner, basic tools: A1
- Assets, Kaggle, Blender, Pages, screenshots: A2
- Render image, rendering: A3
- Audio/video analysis: A4
- Edit engine, effects: A5
- Media in/out (Drive import, drafts, share): A6
- CapCut powers: A7
- Live preview page: A8
- Engine detail upgrade: A9
- Characters: A10
- World: A11
- Camera: A12
- Mood music: A13
- Emotion sfx, ambience: A14
- Mood grades, slow-mo, hold: A15
- QC, job safety, sizes: A16
- Polish round: A17
- engine-final (unit/CI tested, not shipped): A18
- From earlier work, not re-tested: B
- Cannot or not verified: C
- Update log: D

What this MCP can and cannot do. A new agent: trust section A, do not re-test it. Re-check only if a call fails or something looks wrong.
Rule for editing: put a line in A only after a real test (say how and when). Untested or failed things go in C with the error. Never list a guess in A.

## A. Verified by a real test (2026-12-13)

### A1. Repo, runner and basic tools

- Read: `repo_tree`, `repo_read`, `repo_outline`, `gh_repos` (15 repos: 10 public, 5 private), `gh_tree`, `gh_read`, `project_resume`.
- Write: `repo_commit` to `dev` works, including files in `.github/workflows/` (test: probe workflow added 41e4754 and removed 66d79cf). `main` is locked for writes by the tools.
- `check` (typecheck+build+test on dev) returns PASS/FAIL in one call, done within 90 s.
- `run_command` + `command_result`: runs bash on a fresh GitHub runner and returns the output. The first poll can still say in_progress; poll again.
- Runner facts (ubuntu-24.04): 4 CPU, ~16 GB RAM, ~85 GB free disk. Node 22.23, npm 10.9, Python 3.12.3, git, curl and Docker 28 are installed. `ffmpeg` and `blender` are NOT installed (apt has blender 4.0.2).
- Runner network is open: api.github.com, api.iconify.design, api.polyhaven.com, api.openverse.org and context7.com answered HTTP 200. kaggle.com and ghcr.io are reachable (404/401 on unauthenticated probes, which is expected).
- Repo `control-center` (was video_generator) is public: Actions and Pages are free for it. The Worker token is account-wide (it also sees private repos).
- Project memory: `project_start`, `project_checkpoint`, `project_resume`.
- `command_result` shows trimmed output (first 60 + last 200 lines) by default; `grep`, `tail` and `head` search the full log, kept about an hour (test 2026-12-13: grep found a line in the middle of 1202 lines). The image tag :latest builds on main.
- `command_result` `wait_seconds` (live test 2026-12-13, job 4925f0ad, 75 s sleep): a 30 s wait returned in_progress with run_id, a later 50 s wait returned the finished result. Max 50 s per call.
- `actions` with a running run id shows job steps (done / RUNNING / waiting), live test 2026-12-13, run 49070826521. A finished run still shows error lines + log tail (unchanged).
- Images from `run_command`: files (jpg/png under 900 KB, max 4) written to `$CLAUDE_OUT` come back as images in `command_result` (live test 2026-12-13, job 09e09ecc, png 18 KB). Only for runs started after the workflow shipped to main; other file types are not returned.

### A2. Assets, Kaggle, Blender, Pages, screenshots

- Kaggle (`kaggle.yml`, repo secrets set; test 2026-12-13): `quota` returned GPU 30 h and TPU 20 h weekly; a CPU script run completed and returned its output file (4 CPUs). A GPU run completed on a Tesla T4 (15 GB) after waiting in the queue for more than 6 min. The `kaggle` tool's quota and status were called and work. Output links are public for a day. AI (Benchmarks) quota is not shown.
- Background removal: in `run_command` (setup python) `pip install "rembg[cpu]"`, then `python scripts/remove_bg.py <file|https url> <out.png>` (about 1 min; `commit_message` saves it). Test 2026-12-13 on a dog photo: clean edges.
- Asset search (`find_asset` code): Iconify icons (license per icon set), Openverse cc0/pdm photos, Poly Haven CC0 models/textures/hdri (say they come from Poly Haven). Tested live from a runner and by the `find_asset` tool 2026-12-13 (icon, CC0 photo, Poly Haven model returned urls; urls not downloaded). Openverse anonymous rate limit unknown.
- Blender 4.0.2, CPU only: in `run_command` (setup none) run `sudo apt-get update && sudo apt-get install -y --no-install-recommends blender python3-numpy` (~30 s), then `blender -b --factory-startup --python-exit-code 1 -P scripts/blender_demo.py -- <outdir>` (glb + Cycles preview, 8 s for a small model). `commit_message` saves the files. Not in the render image on purpose.
- GitHub Pages is on: commit to `projects/<name>/` on dev, then `ship`; `pages.yml` publishes to https://hmsojibol999-commits.github.io/control-center/<name>/ (public). Test 2026-12-13: run 49014075242, /hello/ loads.
- Screenshot workflow (`screenshot.yml`): headless Chromium with software WebGL renders a Three.js scene to jpg in about 1 min (test 2026-12-13, run 49012764122). The `screenshot` MCP tool works (live 2026-12-13): a Pages url (390 px, 200, no console errors) and a repo HTML file (`examples/three-test.html`).

### A3. Render image and rendering

- Render image (ghcr.io/<owner>/docuvideo-render, ffmpeg + fonts + Chromium) builds in Actions and the sharded render runs inside it (test: build run 49008935740, render run 49009379902 from dev).
- A sharded render runs from a branch when the workflow is started on that branch (same test, `gh_run_workflow` with ref dev).
- Render image used directly (test 2026-12-13, run_command with setup none): `docker pull ghcr.io/hmsojibol999-commits/docuvideo-render:latest` works anonymously; `docker run --rm <image> bash -c '...'` runs there as root. It has ffmpeg 6.1.1 and numpy 2.5.5 but not faster-whisper or librosa. Inside it `pip install faster-whisper librosa scipy soundfile` took 16 s (faster-whisper 1.2.1, librosa 1.0.1) and the `small.en` model 4 s (whole docker step 25 s). Not baked into the image on purpose (the voice stack shares it; version clash not tested).
- Plain runner, same packages (test 2026-12-13): apt ffmpeg 16 s, pip 22 s, `small.en` download 3.5 s, 4 CPUs, 15 GB RAM.
- `render_html` draft (live 2026-12-13, job 498d3d17, edge voice, 1080x1920, 5.4 s): -15.7 LUFS, TP -1.6, script 13/13.
- `make_image` works (live 2026-12-13). `make_video` 1 scene (job 2fb122b4, 4.4 s): -15.4 LUFS, TP -2.4, script 10/10.
- `make_video` loudness filter (test job 4e045617, pink noise, filter only): -53.0 to -16.3 LUFS; +6.5 dBFS clipping to -16.0 LUFS, peak -3.3.
- `:dev` render image pulls and runs (run 0685daf5); `screenshot.yml` started on dev succeeded (run 49077598756). Sharded render, screenshot and analyze-media pick `:dev` on a non-main branch, `:latest` on main (analyze-media on dev not run). In `run_command`, pull `:dev` by name.
- Sharded render speed and size (2026-12-13, one run each, old -> new): 17 s 1080p 741 -> 538 s, 80.6 -> 51.5 MB; 35.8 s vertical 974 -> 591 s, 138.5 -> 81.3 MB (CRF 18, 2.5 s chunks, all 4 cores). SSIM new vs old mean 0.975, min 0.959, no dip at chunk joins. A 6 s voice video: 115 s when the line is cached, 252-287 s with a new line. A prebuilt voice image gave no gain (252 -> 268 s).
- Chromium frame probe (`scripts/kaggle_gpu_probe.py`, one run, small test page), s/frame with swiftshader / egl / vulkan flags: GitHub runner 1.13 / 0.55 / 0.56, Kaggle CPU 1.78 / 1.16 / 0.83. No GPU was used in these (all software renderers).
- Toolbox batch 1 real render (2026-12-13, `render_html` preview, `engine_ref` dev, job 9dd2c5d3, `examples/libs-test.html`, 1280x720): lib/*.js were served in the real render path; SplitText chars, DrawSVG curve, Lottie square and the gl-transitions crosswarp A to B all showed in the frames. Not verified: MorphSVG, MotionPath, Flip, CustomEase; full video render (preview only).
- Skills library live (2026-12-13, after ship 78893a9 and connector refresh): `list_toolbox` with topic `skills` returned the 5-skill index and topic `skill:bangla-video` returned that skill's text. Not verified: that the skills improve videos or save tokens (A/B measurement still open).

### A4. Audio/video analysis

- `analyze_media` tool (live test 2026-12-13, render a47d2e90, 22.7 s): measurements, images, Cloudflare Whisper transcript with times, script match; an added script word was reported missing and confirmed by the second model. If it answers running, call again with `id`. Not tested live: long files.
- `analyze_media` voice and sound lines (live test 2026-12-13, render e1ec3a15, 7 s, edge voice, draft): report showed pitch (median 189 Hz), pauses, speech speed (179 words/min), a 'sounds' line, CF Whisper 19/19 words, 0 faults. The tool needs the full 32-hex job_id (a short id gives 'Bad job_id'). Static-text video is reported as 'picture does not change' (expected). Not verified: that the draft render had music, so music detection is NOT proven live; laughter and cheering not verified.
- Sound tags (live tests 2026-12-13, freesound CC0 clips, job 007c829e and Worker urls): music, applause and noise caught; speech and silent gaps clean in a 48 s mix. Laughter: sure in only 1 of 5 clips. Only what these clips showed; not a general accuracy figure.
- Compare mode `before` (live 2026-12-13 via Worker): same file against itself gave 0 differences; two different files gave length -1.26 s, loudness +1.1 LUFS and 1 word difference marked UNSURE.
- Cloudflare fallback (live 2026-12-13, job e15f3393, url ending `#nocf`): transcript came from faster-whisper small.en on GitHub and the report names the source and the reason.
- 'UNSURE words' line (live 2026-12-13, job 82774d9b, applause clip with `#nocf`): the one word heard at 4.7 s, inside an applause span, was marked UNSURE. A word outside the sound spans (Cloudflare run, 'Thank you.' at 0.0 s) got no line, as intended.
- Ear report (live 2026-12-18, black-hole-clock job 473f3f61..., 60 s): `analyze_media` with `ear: basic` gives per line level, pitch, pace and loudness jumps (7 lines, about 2-3 min); `ear: models` adds `heard=` emotion and MOS per line (about 5 min). All numbers carry UNSURE labels: emotion not verified on TTS voices, MOS tested on 18 edge lines, not judged by a human ear. `gh_releases` reads `ear.txt` from an analyze tag. A big Google Drive file works as url `https://drive.usercontent.google.com/download?id=<ID>&export=download&confirm=t` (the plain uc?export=download link gave an HTML page).

### A5. Edit engine and effects

- Edit pre step `crop` (test 2026-12-14, run_command job 6627169a, generated 1000x2000 test picture): box [0,0.36,0.84,0.8] gave 840x880 as calculated; a reversed box was rejected. Not verified: a real photo or screenshot, a full edit job using it.
- Music ducking in the edit engine (test 2026-12-14, job d4ef15bc, render image, sine music + edge voice, filter only): `sidechaincompress` (threshold 0.02, ratio 10, makeup 1) put the music at -24.3 LUFS during speech and -19.8 LUFS after it (about 4.5 dB lower; raw music level not measured). Whole-file loudness (`loudnorm` last) hides this: do not judge ducking from the final mix. Real edit video with real music not verified.
- Alpha overlay (test 2026-12-14, job 9ca339c9, render image): `python scripts/overlay_render.py page.html out.webm --size 540x960` renders a seek(t) page with transparent background to VP9 yuva420p (90 frames, 540x960, small page: 6.5 s). Alpha plane measured YMIN 0 / YMAX 255. `edit_run.py` plan `overlays:[{src,at}]` composites it over the edit (decoder libvpx-vp9 is forced for .webm; native one drops alpha). Frame sheet showed bar and dot over the video from 0.5 s. Not verified: 1080x1920 speed, long overlays, .mov, overlay over a real phone video.
- Video effects in the edit plan (test 2026-12-14, `scripts/test_fx.sh`, render image :dev, testsrc2 540x960, 4 s): plan `fx:[{type:punch|shake|glitch,at,dur,power}]` runs as ffmpeg filters in `edit_run.py` (punch/shake = `scale eval=frame` + `crop`, glitch = `rgbashift` + `noise`). Same plan with and without fx: mean PSNR inside the three 0.5 s windows 16.3 / 15.4 / 19.8 dB, outside about 40.3 dB (re-encode alone). Frame sheet showed RGB split and noise in the glitch window; punch and shake were measured only, not judged by eye. Overlay FX (shake, push) cannot move the user's video: only these `fx` can. Not verified: real phone clip, 1080x1920 speed, several fx overlapping.
- `FX.kinetic(el,t,words,{per,color,idle,pop,hold})` (test 2026-12-14, `scripts/test_kinetic.sh`): words pop in 3 at a time, the spoken word turns yellow; alpha YAVG 0 at 0.2 s (nothing) and 2.4-6.0 later; composited over testsrc2 with `edit_run.py` overlays. Word times must be OUTPUT seconds: no helper yet maps transcript SOURCE seconds through the cuts for it. Not verified: Bangla text, long captions that wrap.
- Photo parallax (test 2026-12-14, `scripts/test_parallax.sh`, render image :dev + `pip install rembg[cpu]`, OpenCV sample photo messi5.jpg 548x342, 540x960, 4 s): `python scripts/photo_parallax.py PHOTO OUT.mp4 --dur 4 --size 540x960 --focus 0.5,0.4` cuts the subject out with rembg, blurs the whole photo as background and zooms the cutout faster (1.22 vs 1.04). Whole run 51 s including the rembg install and model download; output 120 frames; the clip then ran through `edit_run.py` with a text overlay (4.00 s planned = 4.00 s). Frame sheet: the player grows more than the stands. Known flaw seen in the sheet: a soft ghost of the subject stays in the blurred background (no inpainting). Not verified: portrait phone photos, 1080x1920 speed, photos with no clear subject, rembg on a runner without the pip step (rembg is NOT in the render image).
- GL transition join (test 2026-12-14, `scripts/test_gl_join.sh`, render image :dev, two 3 s 540x960 clips with sound): `python scripts/gl_join.py A.mp4 B.mp4 OUT.mp4 --name crosswarp --dur 0.8 --ease inOut` joins two already edited clips (same size and fps, else it stops with a message): 24 transition frames rendered with FX.transition, result 5.24 s (planned 5.20 s), 156 video frames, audio acrossfade present. Frame sheet showed clip A, crosswarp mid-blend, clip B. Not verified: an unknown transition name gives a clear message (output was cut), 1080x1920 speed, real phone clips, transitions that need extra textures (FX.transition refuses them), joining more than two clips (do it pairwise: join, then join the result), HEVC input.
- 30 s motion test edit (test 2026-12-14, `scripts/test_motion30.sh`, run_command job f9f4fcc0, render image :dev, TEST media only, 540x960): parallax photo clip 6 s -> `gl_join` crosswarp -> clip with plan fx punch/shake/glitch + zoom + text 12 s -> `gl_join` crosswarp -> graded clip 14 s -> final `edit_run.py` with music (duck) + `FX.kinetic` alpha overlay (900 frames, 46.5 s to render). Result: 30.40 s (planned 30.40), 912 video frames, audio present, 6.1 MB, -15.8 LUFS, LRA 0.9 LU, true peak -11.4 dBTP. Whole run 187 s (setup 14, parallax 72 incl. rembg model, three edits 15, two joins 21, overlay 47, final 9). Frame sheet (8 frames) showed: parallax photo + text, crosswarp mid-blend twice, glitch stripes/RGB split at 12.3 s, kinetic words with the spoken word yellow over the joins (overlay is applied last, so joins do not touch it), no caption at 24 s as planned. Local `analyze_media.py` reported 'picture does not change' 20.5-30.4 s: that is the static rgbtestsrc test source, not a defect. Not verified: punch and shake as MOTION (still frames only), music ducking in this mix (not measured), sound tags (module `ai_edge_litert` missing in the image), real phone clips, 1080x1920 speed, Bangla kinetic text. The `analyze_media` TOOL was not used: it needs a job_id or public url and this file stays on the runner.
- Edit job `pre` steps (test 2026-12-14, run 49216909526 `edit-media-test.yml`, commit 81e764f, TEST media only, 540x960): `edit_job.py` render payload `pre:[...]` runs parallax / edit / join / overlay steps before the plan, each writing a new file into the draft's media folder (an existing name is refused). Job `render2` ran all four in one draft job: parallax 3.0 s -> edit with fx punch 5.00 s (planned 5.00) -> crosswarp join 7.21 s (planned 7.20) -> alpha overlay 120 frames (4.4 s to render) -> final plan with the overlay 7.00 s (planned 7.00), 540x960, 30 fps, -15.5 LUFS, peak -13.4 dBFS; the status file listed chain-final.mp4/log/summary/frames. `edit-media.yml` installs `rembg[cpu]` only when the payload contains `"parallax"`. Probe, render (old payload) and transcribe jobs of the same run still passed; the draft was deleted at the end. Not verified: the frame sheet of this run was not looked at, `preview:true` with pre steps (halved sizes), real phone clips, 1080x1920 speed, bad-input messages (wrong file name, duplicate out name), a file over 100 MB.
- Words mapped through cuts (test 2026-12-14, `scripts/test_words.sh`, run_command job f8b51095, render image :dev, commit 3533291; hand-made transcript, 10 s test clip): `python scripts/edit_run.py PLAN MEDIADIR OUT --words transcript.json --words-src a --words-out words.json --words-only` writes `[{text,start,end}]` in OUTPUT seconds for `FX.kinetic`. Plan with clips 1-3, 5-8 and 8-10 at speed 2, no transitions: one 0.2-0.5, two 2.5-2.8, fast 5.5-5.7 (all as worked out by hand); same plan with a 0.4 s fade: two 2.1-2.4, fast 4.7-4.9. A word spanning the end of a clip (middle outside in..out), a word in a cut gap and a word before the clip were dropped; no video was written with `--words-only`. In `edit_job.py` the pre step `{type:words,...}` ran and an overlay step with `__WORDS__` + `words` rendered (180 frames, 11.1 s); alpha at 2.6 s (word on) YAVG 1.16 (not compared with a frame without a word in this run). Not verified: the words step inside a real draft job (the e2e workflow has no transcript fixture), Bangla words, words in a transition overlap, several source files.
- Parallax background fill (test 2026-12-14, `scripts/test_fill.py`, job a004a44e, render image :dev): `photo_parallax.py` paints the cutout out of the background (pull-push fill, numpy + PIL). Synthetic square: hole error 127.7 before, 4.6 after; 12 MP in 1.1 s. messi5.jpg frames: no colour ghost; a smooth soft patch remains where detail is missing (it is not true inpainting).
- Effect frames in the sheet (test 2026-12-14, `edit-media.yml` on dev, commit 6d70ffd): preview with wipeleft + shake + glitch gave frames labelled FX at 2.30, 4.60 (wipe mid-blend seen) and 6.70 s (RGB split seen); the 2.30 s shake frame is unclear by eye. e2e run 49256779127: probe, render, render2, transcribe all success. Not verified: the 50 s wait in `edit_media result` through the Worker (needs ship), moments of a gl_join in a sheet.
- Mixed Bangla+English lines and eye check (tests 2026-12-14, run_command jobs bf4d5d8c and 3fb60ce1, render image :dev; edit_media job 935cdc8a on the Drive clip, preview 540x960, commit 6608184): Noto Sans Bengali has NO Latin glyphs (fc-list charset 41; English drew as boxes). `font_for` now gives FreeSans to lines with Bengali AND Latin letters: English draws, but the line is plainer (not bold) and the Bengali vowel sign 'ো' looked broken by eye (small image, unsure). Bengali-only and English-only lines are unchanged. A temporary `apt install fonts-beng-extra` (Ani, Jamrul, Likhan, Mitra Mono) also covers Latin; Likhan looked best, none is as clean as Noto; NOT added to the image. Proper fix not built: draw Bengali and Latin runs separately. Same job: pre edit x2 + gl_join crosswarp 0.8 s (5.22 s vs 5.20 planned) + shake power 50 at 0.5-1.5 s: the frame at 2.60 s (labelled FX) showed the crosswarp mid-blend (globe lines warped into clouds); shake frames at 1.00 and 1.30 s were zoomed in and shifted against 0.3 s (still frames only, motion not verified); `edit_media result` answered in_progress with a call-again hint, then the sheet. Not verified: FreeSans on the :latest image, a real mixed `subs` line in a job, 1080x1920, shake as motion.
- Chromium captions for mixed Bangla+English lines (test 2026-12-14, run_command job b39f2a19, render image :dev, commit 08fd5f1, 540x960 testsrc2 + music): `texts` and `subs` lines with Bangla AND English letters are drawn by Chromium into transparent PNGs (one browser start for all such lines; Noto Sans Bengali then Noto Sans, bold, font per script) and laid over the video with `overlay` from `at` for `dur`. Frames at 1.0 s and 3.0 s showed clean Bengali (the vowel sign o fine), bold English, a long line wrapped into 4 lines, yellow text colour and a red box ("Hello হ্যালো World"). Bangla-only and English-only lines still use drawtext (unchanged). Result 4.00 s = planned, audio present with the music input (music index now `inputs.count('-i') - 1`). If Chromium is missing or fails the line falls back to drawtext + FreeSans. Not verified: a real mixed `subs` job through edit_media (needs ship), 1080x1920, preview scaling, speed with 30+ mixed lines, emoji.

### A6. Media in/out (Drive import, drafts, share links)

- Real phone clip (test 2026-12-14, media-test1 via edit_media, HEVC 1080x1920 30 fps 19.2 s, run_command-free draft jobs): t3 preview 14.80 s = planned; Bangla `texts` drew correctly, Bangla `subs` drew, English words inside `subs` drew as boxes. t4 preview (trim, zoom, speed 2, fade, grade, text, fx) 11.40 s vs planned 11.32 (engine said OK); fade blend and punch zoom seen in frames. t5 final (preview false, pre: edit + edit + gl_join crosswarp, 1080x1920): 4.40 s = planned, 15.2 MB, glitch RGB split seen at 0.3 s; shake only unsure (slight zoom at 1.45 s); the crosswarp mid-blend was not inside a sampled frame. Transcribe ran but the clip has no speech (0 segments). Not verified: parallax (no photo), kinetic/overlay on a real clip, Bangla kinetic, music mix, job run time.
- Drive link download on a runner (test 2026-12-14, run_command job 825196ee, `pip install gdown` 6.5.2, `gdown <file id> -O big.bin`): the public ~500 MB example file from the gdown README came down in 9 s (about 55 MB/s), 498881336 bytes, md5 256c2a82... equals the README value; gdown followed the confirm=t redirect by itself. Not verified: Sajib's own file set to 'Anyone with the link', files over 2 GB, Drive throttling after many downloads of one file (Drive help says such blocks reset within about 24 h), share-link formats from the Drive app (`--fuzzy`).
- Sajib's own Drive file (test 2026-12-14, run_command job 24ce399f, link ending `view?usp=drivesdk`, 'Anyone with the link'): `gdown <file id> -O user.bin` took 3 s for 21.4 MB; ffprobe: mp4 h264 1280x720 24 fps + aac, 129.5 s, plus a 1280x720 mjpeg stream (looks like cover art, not checked). gdown 6.5.2 has NO `--fuzzy` option (error 'unrecognized arguments'): the importer must cut the id out of `/file/d/<id>/` itself. Not verified: his files over 100 MB, edit jobs on this clip.
- Import by Drive link into a draft (test 2026-12-14, `edit-media.yml` started on dev with mode `import`, run 49239181447, commit ab35412+84f8b94): payload `{drive_id,name}` -> runner `gdown` by id, ffprobe check (needs a video stream), new draft `media-yymmdd-<12 hex>` created and the clip uploaded; Sajib's file came in as clip.mp4: 21.4 MB, 129.5 s, h264 1280x720; the result file `import.txt` was read with `edit_media result`. A probe job (Worker tool, run 49239323859) on the imported draft then ran: summary and 12-frame sheet of the 129.5 s clip came back (audio -13.3 LUFS). The test draft was deleted.
- Media ids (task 4, commit 5e532dd, 2026-12-14): `pickMedia` (src/edit-flow.ts, unit-tested) picks the release of a media id; drafts and published `media-` releases both count; two releases with one tag give an error that names both with their files; `edit_media delete` and `media_fetch.py delete` refuse published releases; `prune` still touches drafts only. Runner side (`media_fetch.py` find/create/put/get) re-tested with a second import (run 49239884820, dev): Sajib's clip imported again, draft deleted. Not verified: a published release read on a real runner, the duplicate-tag message live, the new `edit_media` code through the Worker (needs ship + connector refresh). First try failed with 'no draft' because the release list lags right after create; `media_fetch.py create` now waits until the draft is listed. Not verified: the `edit_media` action `import` through the Worker (needs ship + connector refresh), files over 100 MB, Drive throttling, a link that is not 'Anyone with the link' (message untested), non-Drive links (refused by design).
- Public tap link (test 2026-12-14, `edit-media.yml` on dev, commit ee8b8d0): a 5 s preview render of the imported clip, then mode `share` payload `{file:'result-<job>-sharetest-preview.mp4'}` made release `share-c4d92a6e1f8b4350`; an anonymous curl of the link gave HTTP 200, 595801 bytes, ffprobe 5.0 s. Not verified: tap download on the phone, share/list/delete through the Worker (needs ship), files over 100 MB.
- Big file (test 2026-12-14, generated 1080x1920 HEVC 30 fps 150 s noise clip, 359.5 MB, made by `media-draft-test.yml` input `big_id`): through the live connector, probe ok; preview render 150.00 s (24 MB). Final at CRF 18 without a cap failed to upload (HTTP 422; 5 s of it measured 62.4 MB, so size over 2 GiB is the likely cause, not proven). With `-maxrate 20M` (commit 689bd9f, run from dev) the final was 380.3 MB, under 14 min; mode `share` via the live Worker gave a public link (HTTP 200, 380335296 bytes, 150 s), then deleted. Not verified: Drive import of a video over 100 MB, real phone footage this long, the 2 GiB error message live.
- Through the Worker (tests 2026-12-14 after ship ddf8f03): `edit_media import` with Sajib's Drive link made a new draft (clip2.mp4, 21.4 MB, 129.5 s, h264 1280x720; `result` first said in_progress with a call-again hint, then showed import.txt; draft deleted). `edit_media result` returned a finished probe (job 341f8824) and a render preview with 2 pre edits + gl_join + shake (job 935cdc8a). Not verified: a Drive link over 100 MB, the message for a link that is not 'Anyone with the link'.

### A7. CapCut powers (project capcut-upgrade, tested 2026-12-14)

- `scripts/test_capcut.py` in the render image :dev (run_command job 66c15b46, commit b9ff77a, self-made ffmpeg media only): 19 of 19 PASS. Numbers: reverse brightness 201 -> 26; freeze held 55/55 frames (5.00 s); speed ramp + transition after freeze 4.90 s; filters measured (warm 1.8, cool 1.9, bw 89.8, vintage 25.1, cinema 6.0, vivid 1.3, fade 21.4, sharp 0.7, blur 14.0, vignette 30.7); stabilize frame change 36.8 -> 26.3; denoise picture noise 12.9 -> 8.1, sound noise 0.168 -> 0.044; text styles box/clean/outline/yellow/title drew; autocut 4.00 s -> 2.19 s (2 parts); beatsync 7 cuts at 120 BPM; rmbg 15 frames, subject 16% of the frame. Also passed: short silent edit, rotate/flip/crop, fit blur, split screen box, chroma key, mask circle/rounded, blend and opacity, keyframes x/opacity/scale, layer timing + layer sound + sfx.
- Wired in: `edit_job.py` pre steps autocut, beatsync, rmbg; agent guide `list_toolbox` topic `skill:capcut-powers` (commit 1809404, `check` PASS).
- Not verified: the frame sheet of these tests was not looked at by eye; the powers through the live Worker (needs ship + connector refresh); see C, PENDING_REAL_TESTS.

### A8. Live preview page (project live-preview, tested 2026-12-15, NOT yet with real GitHub token)

- Server (run_command job f98d80ba, `wrangler dev --local`, fake secrets): page 200, wrong/short token 404, bad file paths 400, /ws 101, a real MCP tools/call (list_presets) appeared in /events and over WebSocket (run, then ok).
- Browser (run_command job 669a7c39, Playwright headless Chromium 390x844, GitHub routes mocked): link Live, file pick loads iframe, sha change reloads it, Activity shows 3 real tool calls (2 ok, 1 error), Jobs shows running/success/failure cards, no overflow, 0 console errors; 4 screenshots seen by eye.
- Not verified: real /head /file /runs with GH_TOKEN, a real phone, WebSocket after long idle, free-plan request use under polling, /lib/*.js in preview.
- Real phone (Sajib, Android Chrome, 2026-12-15, after ship e24add3): page opens, 'Live' + real dev sha (ae3868f) = real /head works; real file list shown = /list works; Activity feed showed project_resume, repo_outline and run_command live with short summaries; Jobs tab badge showed 1 running job. Not looked at yet: Preview of a real file, Jobs cards in detail, WebSocket after long idle, free-plan request use.

### A9. Engine detail upgrade (project engine-detail-upgrade, tested 2026-12-15)

- Characters: `FX.character` (scripts/fx-characters.js) and `FX.bubble` (scripts/fx-bubble.js) are served as lib/fx-*.js. `examples/characters-test.html` (8 s, 1080x1920, 4 SVG people, typing bubbles, red X, green tick) rendered at 30 and 60 fps (jobs 86c5779d, 4ec3c4df); frame sheets looked at by eye: sharp, poses and bubbles as planned. AI `make_image` did NOT keep one face (same prompt gave different face/age/hair): recurring people = SVG, AI only for one-off pictures. Skills `english-shorts` and `characters` are in `list_toolbox` (13 skills).
- Preview motion scan (`render_html.py`, ~150 samples: biggest changes, one-frame flashes, stills >= 3 s; commit d517d99): test `examples/scan-test.html` (job 61292e7a) found the flash at 2.00 s and the still 2.2-7.8 s. It exposed a seek-pure bug in `FX.bubble` (struck 'about' ghost), fixed in 9c7831a and re-previewed (job e002adc2): ghost gone. Not verified: scan time cost on long voice videos; the Ep01 red flash at 4.6 s was not re-checked.
- `gl_join` 'blocked gsap.js' fixed (2e67a9a, crosswarp join of 2 test clips ran with no 'blocked' line).
- 30 vs 60 fps (one run each, same time, 8 s test page, 1080x1920, no sound, no voice, engine dev; times from the GitHub API): 30 fps whole run 126 s (Timeline job 87 s), 60 fps 149 s (Timeline 108 s), so 60 fps is about 18% slower overall and about 24% slower in the timeline job; file 1.13 MB vs 1.39 MB (+22%). `analyze_media`: h264 30.0 / 60.0 fps, both sheets clean. Not verified: a 54 s voice short (time may scale differently), a second run (variance unknown), smoothness of motion by eye (still frames only). Unsure: the 60 fps sheet at 0.0 s shows a small dark mark above the girl's head, not in the 30 fps sheet (not investigated).

### A10. Character acting (project engine-emotion-and-range, task 7, 2026-12-15)

- `FX.character` has 12 expressions (neutral happy surprised sad angry cry laugh scared love tired proud shy) and 17 poses (idle talk explain point wave cheer hips shrug think walk run sit clap jump hug thumbsup facepalm). Test page `examples/characters-emotions-test.html` (29 figures, 5x6 grid, 1080x1920), `render_html` preview with `engine_ref` dev, job 071288dd: all 29 drawn and in frame, 8 motion frames, no flash. Looked at by eye at small size: the new expressions and poses are drawn and different from each other. Not verified: fine details (tears, hearts, hand shapes) at full size, motion of walk/run/jump as an animation (still sheet only), full render.
- `FX.character` types and props (task 8, commit 0297e37, 2026-12-15): `age` child/elder, glasses, props phone book bag cup laptop. Test page `examples/characters-types-test.html` (7 figures, 1080x1920), `render_html` preview with `engine_ref` dev, job 8292768b: all figures drawn and in frame, 8 motion frames, scan: no flash, no still. Looked at by eye at small size: child and elder look different from adults, glasses and grey hair drawn, book/bag/laptop clearly seen. UNSURE: phone and cup are very small (look like a dot/ring in the hand). Not verified: full size, props in motion, other poses with props, full render.
- `FX.character` lip sync, emotion tag, look (task 9, commit 73e57af, 2026-12-15): options `words:[[start,end,text]]` (mouth moves in word times), `emo:[[from,to,emotion]]` (expression from the emotion tag: happy, angry, tender=love, scared, sad seen), `look:'#id'` in keys (eyes toward another element). Test page `examples/characters-sync-test.html` (3 figures, 6 s, 1080x1920), `render_html` preview with `engine_ref` dev, job ff8d5d01, `check` PASS. Looked at by eye at small size: angry brows at 1.0-1.8 s, hearts on the girl 2.7-3.2 s, sweat drop on the man 3.8 s on, sad girl 4.8 s on, no flash. UNSURE: mouth shapes in word times and eye direction are too small to judge in the sheet; the girl's talk pose raises one arm high. Not verified: lip sync against a real voice take, full size, motion.

### A11. World (project engine-emotion-and-range, task 10, 2026-12-15)

- `FX.world(el,t,{place,time,at,dur,weather,weatherAt,cars,seed})` (scripts/fx-world.js, commit 8098009/ac84488; skill `world`): SVG room, classroom, street, office, park; time day/night/sunrise/sunset/0..1; weather rain/storm/snow. Test page `examples/world-test.html` (9 small scenes in a 3x3 grid, 1080x1920), `render_html` preview with `engine_ref` dev, job 2dea15bb, `check` PASS. Looked at by eye at small size (4 sheets + 8 motion frames): all 9 scenes drawn and in frame; sunrise moves from night with moon and stars to a warm horizon sun and a bright day sky; night lights the windows and lamp glow; rain streaks and snow dots fall and grey the sky; street car and dashes move; classroom clock hands turn; motion scan: no flash, no still of 3 s or more. Not verified: full-size look, 60 fps speed with weather, FX.character standing on the 68% floor line, other aspect ratios, a full render.

### A12. Camera (project engine-emotion-and-range, task 11, 2026-12-15)

- `FX.cam(target,t,{moments,hand,breathe,pan,depths})` (scripts/fx-camera.js, commits b978775/9483474; skill `world`): handheld sway, emotional push-in moments (hold or return), pan, breathing, depth layers for parallax. Unit test src/__tests__/fx-camera.test.ts (check PASS). Test page `examples/camera-test.html` (6 cells, 8 s, 1080x1920), `render_html` preview with `engine_ref` dev, job 7316f32f: all 6 cells drawn; looked at by eye at small size: push-in grows the figure at 2.5-5 s and the 'then back' cells return by 7 s, pan moves the scene sideways, layers move at different speeds; motion scan: biggest change 2.0 s, no flash, no still of 3 s or more. UNSURE: a thin edge line at the bottom of the last cell at 7.0 s (not investigated). Not verified: handheld feel by eye in motion (stills only), full size, use with FX.character on the same scene, full render.

### A13. Mood music (project engine-emotion-and-range, task 12, 2026-12-15)

- `scripts/mood_music.py` makes 7 moods by code (numpy only, no licence issue): happy sad tense epic calm funny romantic. `render_html` `music` accepts a mood name (commits bfa3d20, ce3d35c, 7f33e67, cb8f156). Test `scripts/test_mood_music.py` (run_command job a46b1a4a, python + numpy, 2026-12-15): all PASS: 12 s length, peak 0.3-0.55, no NaN, same input = same sound, not silent in the middle, fades in/out, all 7 moods differ, calm softer in highs than funny, lengths 1 / 2.5 / 40 s work, unknown mood refused. Not verified: by ear (taste), a real render with a mood name, ducking under voice (task 13), `analyze_media` music tag on it. UNSURE: 'funny' centroid 5799 Hz is very bright.

### A14. Emotion sfx and ambience (project engine-emotion-and-range, task 13, 2026-12-15)

- 7 new code-made sounds in `scripts/sfx_library.py` (numpy only, no licence issue): sigh gasp sad_sting tense_sting room_tone crickets crowd_murmur; names in `SFX_NAMES` (`cloudflare/htmlspec.ts`) and one line in `list_toolbox` (commits 4e37083, ad40365, d294f83). Test `scripts/test_sfx_emotion.py` (run_command job cff7eb3a, python + numpy): ALL PASS, 58 checks (exists, length, no NaN, peak, same input = same sound, not silent in the middle, starts/ends near zero, centroid range). First run failed on crickets (length off by one with the bell envelope); fixed in eb9b842. Ducking: `render_html.py` already ducks music (sidechaincompress ratio 6) and effects (ratio 3) under voice, read in the code (lines 394-406). Not verified: sounds by ear, ducking measured in a real render, ambience as a seamless loop (they are 3 s clips; looping not tested), a real render with these names, `analyze_media` sound tags on them.

### A15. Mood grades and slow-mo/hold (project engine-emotion-and-range, task 14, 2026-12-15)

- `FX.grade(el,t,{look,at,dur,amount})` has 5 new looks: faded sad tense happy romantic (`scripts/toolbox.js` LOOKS). `FX.timewarp(t,segs)` in `scripts/fx-time.js` (`<script src="lib/fx-time.js">`): slow-mo or freeze at emotional beats as a pure function of t; segs `{at,dur,rate,recover}`; `FX.timewarp.rate(t,segs)` gives the speed. Commits fea93aa, 9a4293a, 1a202f8, 4b989d8. Tests: `src/__tests__/fx-time.test.ts` (check PASS on dev) and preview job 6bc9f518 of `examples/grade-test.html` (engine_ref dev, frames 0/1.5/2.5/3.5/5/6.5 s). Measured in the preview: looks ramp 0 at 1 s to full at 2 s; timewarp slow x0.25 at 2-4 s (scene 2.5 at t=4), catches up x2 until 5.5 s, freeze at 6-7 s (scene stays 6.00 at t=6.5), numbers match the maths. Not verified: looks by taste at full size, slow-mo feel in a real video with voice (voice and captions must use real t), a real final render.

### A16. QC, job safety, sizes (project engine-emotion-and-range, tasks 38-45, 2026-12-16)
- Preview report finds off-screen/cut/unsafe text and placeholder text (seen on planted faults) and states output size and fps.
- `scripts/asset_manifest.py`, `scripts/script_check.py`, `scripts/design_check.py`: unit tests PASS (planning/QC only).
- Render at 1920x1080 and 1080x1080, 30 and 60 fps: exact (local run in the dev image, ffprobe).
- Duplicate-render guard in `render_html`: unit tests only, not tried on the live Worker (needs ship). Best effort, in memory.
- Downloads never follow a redirect away from https (`scripts/test_download_guard.py`).

### A17. Polish round (project engine-polish, 2026-12-16)

- QC tests re-run on a fresh runner: `test_layout_scan`, `test_script_check`, `test_asset_manifest`, `test_storyboard` all print ALL PASS. Commit 1cf5710: storyboard refuses NaN/inf and no longer crashes when id/mood/music is a list.
- Previews on dev (1080x1920, stills + motion scan, no sound; from the project report, not re-run when writing this line): characters-sync, world-test, camera-test, test-video-3 (3D), type, motion, diagram, cut, light, text3d tests all drew; flashes only where planned.
- Old example `examples/html/test-short.html`, preview at 1920x1080 and 1080x1080 (60 fps): drew, voice timings fine, no flash. The page is portrait-only: in 16:9 it sits in a narrow left column, in 1:1 the bottom is cut; layout scan reported 17 and 15 OFF SCREEN items.
- A page that reads VOICE needs the voiceover lines in `render_html` previews: without them 3 preview jobs failed, with them it worked (cause inferred, logs not read).
- Duplicate-render guard: unit tests pass (`src/__tests__/job-guard.test.ts`). Retry limit 2 and the size/fps fallback line are skill text only, no code enforces them.
- Not verified here: motion feel in playback, mouth shapes and eye direction at full size, 3D scene 2 look, synthwave sun colour, sounds by ear, 30 fps and a render with audio (the old project measured 30/60 fps with ffprobe on a 2 s silent clip).

### A18. engine-final on dev (checked 2026-12-17: CI on c4e261c, 'Python tests' and 'Typecheck and test' = success)

Unit/CI level only, not shipped to main:
- `scripts/preflight.py` (test_preflight in CI).
- `upstream_list`/`upstream_call` gateway code (gateway.test in `npm test`).
- Render run times helper (run-times.test in `npm test`).
- Screenshot VOICE stub for repo video pages (test_shot_voice in CI).
- Sound presets module (test_sound_presets in CI).
- Pixel effects (fx-pixel.test in `npm test`).
- `ear_naturalness` and `ear_report` logic (their tests in CI; this says nothing about how well they judge voices).

Live render on dev (2026-12-17, job 853164cc53ad41f2bf5f12fb749863dc, commit b4645bc, 4 s, 360x640, 30 fps, one runner, not on main yet): the render report shows `engine <sha> (<branch>)`, `html <ref>` and `CHECK OK: video+audio, ...` lines (REPORT_V2, MEDIA_CHECK). Not tested: the multi-runner path and a CHECK WARN case on a real render.

### A19. AV intelligence engine (project av-intelligence-engine, tasks 1-8, 2026-12-18, dev)

- `scripts/evidence.py` (18 checks) and `scripts/manifest_check.py` (19 checks): unit tests PASS on a runner. `frame_picker.py` and `sensors.py` were committed with pure tests; their results were not re-read when writing this. None of the four was run on real files when this was first written.
- T1 real test (2026-12-18, project av-intelligence-engine-2): Sajib's real clip (Drive, 12.7 MB, 47.7 s, 1014x576, 24 fps, anime, not engine-made). Runner needs `sudo apt-get update` + `apt-get install ffmpeg`, `pip install gdown numpy opencv-python-headless pillow`; download with `gdown <file id>` (no --fuzzy). `frame_picker` 3.9 s, `sensors --picks` 2.3 s, `evidence` OK. frame_picker default `--limit 16` was used up by cuts in the first 24 s; `--limit 32` covered 1-45.7 s (frames checked by eye). sensors: colours and brightness plausible; motion mostly 'UNSURE: weak match'; one value (-41% shift at 9.58 s) looks wrong; text not read (no tesseract on runner). `manifest_check --lines` on a real engine render (job 7e56dc06, 2 voice lines, 1 sfx): voice, total, text-anchor and sfx differences all reported correctly in a deliberate-error plan; word anchors give UNSURE without timeline.json (T2).
- Skill `timing-pass` (commit 500b8e1): `npm test` 160/160 PASS. Not shipped to the live connector.
- `find_asset`: icon, photo, texture, model and hdri each returned 3 results with licence (2026-12-18). Not tested: that these URLs load inside a render. `footage_query` (make_video) not tested.
- `make_video` footage test (job e5bb4ca8, 2 scenes, 9:16, minimal-light, 7.19 s, spec needs an id per scene): footage for 'mountain lake' and 'city street night' matched the words in the frames I looked at (a mountain lake, a lit city street at night); captions followed the words. Gap of 1.89 s of silence between the scenes. 2 scenes only: quality over many scenes or odd topics not tested. credits.txt is produced.
- Sound: about 200 sfx names and 7 mood musics, all code-made (see list_toolbox topic sounds). No recorded music or sfx library.
- `timeline.json` (T2, 6776465 on dev, verified job 9646ee46): a release asset next to video.mp4: https://github.com/hmsojibol999-commits/control-center/releases/download/docuvideo-<job_id>/timeline.json. Then `manifest_check.py video_manifest.json timeline.json` reads word times (words, cues). Needs engine_ref dev until shipped to main. `--lines report.txt` stays the fallback (voice and total only).

## B. Documented by earlier work, not re-tested on 2026-12-13

- `check_render`, `list_toolbox`, `list_presets`, sharded render workflow with fallback to the single-runner workflow.
- `ship` (merge dev into main when CI passed; main then deploys to Cloudflare; the user must refresh the connector if tools changed), `repo_git`, `repo_search`, `actions`.

- Cloudflare Workers AI `@cf/openai/whisper-large-v3-turbo` (read in the official docs 2026-12-13, no call made yet): input `audio` as base64 string; output `segments[]` with `start`, `end`, `avg_logprob`, `no_speech_prob` and `words[]` with `start`/`end`. Free pool 10,000 neurons per day (shared with `make_image`), this model 46.63 neurons per audio minute, so about 214 minutes a day. The docs name no maximum request size: audio has to be chunked and the real limit tested.

## C. Cannot, or not verified

Weak or unreliable (measured 2026-12-13):
- `make_video` job 2fb122b4 asked for music but `analyze_media` found none (cause not verified); that it ran the new loudness build is not proven.
- Laughter: YAMNet scored 'Laughter' 0.11-0.33 on 4 laughter clips from Wikimedia Commons (below the 0.5 sure level); the sub-classes Giggle, Snicker, Belly laugh and Chuckle were not higher. Do not rely on laughter detection; no threshold was changed (too few clips).
- Whisper writes words such as 'Thank you.' over applause or music. Words inside applause, music, cheering or laughter now get an 'UNSURE words' line (code e5bbad2; live test 2026-12-13 passed, see A).
- From a runner: api.openverse.org answers a Cloudflare challenge (403) now; commons.wikimedia.org upload files answer 429 unless you wait between downloads.

Kaggle GPU for frames: speed NOT measured (2026-12-13 the probe stayed QUEUED over 20 min; paused by the user).

Cannot (by design or by the tools):
- `run_command` with `commit_message` could not push a change to `.github/workflows/` (run fe1d1728); use `repo_commit`.
- Show Cloudflare neurons left today: the Worker has no Cloudflare API token (only `GH_TOKEN`, `MCP_API_KEY`).
- Write to `main` directly (lock in the tools; only `ship` merges).
- Turn on GitHub Pages or change repo settings (no tool for it; the user does it once in the repo settings).
- Use a GPU (GitHub runners have none).
- `run_command`, `command_result`, `check` and `repo_*` take an optional `repo` (same owner). run_command and check need `.github/workflows/claude-exec.yml` in that repo; check runs npm scripts only.
- `render_html` uses the engine from `main` unless `engine_ref` is given; `ref` only chooses where `html_path` is read from (tested: preview run 49050291318 with `engine_ref: dev`).
- Do not put secrets in commands: on a public repo the output sits in a release note for a short time.

PENDING_REAL_TESTS (capcut-upgrade, need Sajib's real photo/video; none done):
- Real phone clip (1080x1920 HEVC): reverse, freeze, ramp, stabilize (shaky handheld), denoise (dark/noisy clip), filters and a real .cube LUT.
- Layers on real footage: PiP, split screen, chroma key on a real green screen, circle mask on a face, blend modes, keyframes.
- autocut on a real talking clip (does the silence level -35 dB fit his voice?).
- beatsync with real music and his photos (are the beats right by ear?).
- rmbg on a moving person (edge quality, 10 s limit, time on the runner).
- 1080x1920 speed of a plan with several layers.

Not verified yet (no test done):
- `gh_create_repo`, `gh_commit` and `gh_run_workflow` on other repos.
- Context7 free terms; Workers AI free quota.


engine-final, not verified (2026-12-17):
- Flags `MIX_V2`, `SOUND_PRESET` (off by default), `STABLE_SEED`: no live render proof.
- Gateway through the deployed Worker: not shipped, not tried live.
- `test_ear_levels`, `test_ear_onsets`, `test_sound_preset_wire` are not in the CI Python list; not run today.

## D. Update log

- 2026-12-13: first version (workbench-upgrade tasks 1-2).
- 2026-12-13: render image and plain runner tested for audio tools; Cloudflare Whisper facts from docs (audio-video-analysis tasks 1 and 10).
- 2026-12-13: tools-gaps-and-live-tests: wait_seconds, actions progress, image return, sound/compare/fallback live tests, UNSURE words over applause/music (tasks 2-11). Neurons-left not possible; laughter detection weak.
- 2026-12-13: rule added to server INSTRUCTIONS: after any audio/video render run `analyze_media` before delivering (task 9). Detection, Worker quota fallback and `before` param were live-tested later the same day (see A).
- 2026-12-16 (engine-polish task 15): added A17 (polish results, tested lines only).
- 2026-12-17: engine-final T33 (part): added A18 and the engine-final not-verified list.
- 2026-12-18: media-eyes-ears shipped (ear in analyze_media, gh_releases, failed-run report; the failed-run report is unit-tested only).
- 2026-12-18: project script-to-best-video, on dev: new skill `best-video`, make-video step 0 (read skills first), picture rule changed to mix per scene (toolbox-doc.ts), server INSTRUCTIONS line for video requests. NOT verified: that a fresh chat follows it without a reminder, and that videos get better (A/B test is task 5).
- 2026-12-18: A19 added (av-intelligence-engine tasks 1-8: evidence, manifest_check, timing-pass skill, asset source checks)
- 2026-12-18: av-intelligence-engine T8b footage test noted in A19; local check PASS on dev; CI run on head requested before ship.
