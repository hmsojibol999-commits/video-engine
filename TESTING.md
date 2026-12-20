# TESTING

## From chat (MCP)
- `check`: typecheck, build, unit tests (also what CI runs).
- Python tests: CI runs the 12 pure ones (job "Python tests"). The rest need the render image (ffmpeg, Chromium, libs). Run them with `run_command` (setup none; `mkdir -p /tmp/outd; chmod 777 /tmp/outd` first, shell tests write to /out):
  `docker run --rm -v "$PWD":/w -v /tmp/outd:/out -w /w ghcr.io/hmsojibol999-commits/docuvideo-render:dev python3 scripts/test_<name>.py` (`bash scripts/test_<name>.sh` for shell tests)
- capcut rmbg needs rembg: `bash -c 'pip install -q "rembg[cpu]"; python /w/scripts/test_capcut.py /out'`.
- Page check without a release: `render_html` with `preview:true`, `engine_ref:"dev"`, width 1080, height 1920.

## Results 2026-12-16
- PASS: asset_manifest, audio_qc, design_check, download_guard, fill, layout_scan, mood_music, script_check, sfx_comedy, sfx_emotion, storyboard, voice_helpers.
- Polish task 2 (12-16): all 8 shell tests PASS in the render image; capcut 19/19 with rembg; toolbox_libs all PASS after the fx-lottie last-frame fix (2c67d2a).
- Not run: `*_live.py`.
- Sizes: 1920x1080 and 1080x1080 at 30 and 60 fps gave exact size, fps and frame count (2 s clip).
- Previews of pages that read VOICE (e.g. examples/html/test-short.html): pass the voiceover lines from the .spec.json, else the preview fails (12-16, 3 jobs).
- Old examples: `en-short-*` and `test-video-2` need voiceover lines (they read VOICE); with lines they render.

## Termux (phone)
Only `scripts/termux_get.sh` and `scripts/termux_upload.sh` run on the phone (`pkg install jq curl`). Tests on Termux: not verified.
