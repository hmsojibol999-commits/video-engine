# DocuVideo MCP

An all-in-one video toolbox that runs from a phone: Claude plans, GitHub Actions does the work. Why it exists: [GOAL.md](GOAL.md).

**Flow:** Claude Mobile → Cloudflare Worker (`video-generator`) → GitHub Actions → GitHub Release. Cloudflare handles MCP requests, GitHub API calls and Workers AI (pictures, transcripts); GitHub's temporary Ubuntu runners do the renders.

## What it does

- **HTML video:** `render_html` turns an HTML animation into an MP4 with voice-over, sound effects and music.
- **Stock-footage video:** `make_video` turns a JSON spec into a narrated MP4 (Pixabay, Kokoro, Remotion, FFmpeg).
- **Editing:** `edit_media` edits your own photos and videos in a private draft.
- **Checking:** `analyze_media` measures words, script match and sound.
- **Workbench:** repo, GitHub account, shell, screenshot, asset search and project memory tools.

## Tools (34)

| Group | Tools |
|---|---|
| HTML video | `list_toolbox`, `get_html_prompt`, `make_image`, `render_html`, `wait_render`, `check_render` |
| Stock-footage video | `list_presets`, `make_video` |
| Media | `edit_media`, `analyze_media`, `screenshot`, `find_asset`, `kaggle` |
| This repo | `repo_tree`, `repo_read`, `repo_outline`, `repo_search`, `repo_commit`, `repo_git` |
| Run and ship | `run_command`, `command_result`, `check`, `actions`, `ship` |
| GitHub account | `gh_repos`, `gh_create_repo`, `gh_tree`, `gh_read`, `gh_commit`, `gh_runs`, `gh_run_workflow` |
| Project memory | `project_start`, `project_checkpoint`, `project_resume` |

What has really been tested: [CAPABILITIES.md](CAPABILITIES.md).

## Repository map

| Path | Holds |
|---|---|
| `cloudflare/` | MCP gateway (`worker.ts`), tool definitions, toolbox and skills text. |
| `src/` | Spec validation, `make_video` pipeline, Remotion scenes, flows, unit tests. |
| `scripts/` | Render, edit and analysis engines, `toolbox.js` (`FX` helpers), test scripts. |
| `.github/workflows/` | Render, edit, analyze, shell, screenshot, Pages, Kaggle, image build and CI jobs. |
| `docker/render/` | Render image (FFmpeg, fonts, Chromium). |
| `examples/` | Sample specs and HTML pages. |
| `presets/` | `make_video` presets, loaded by `src/presets.ts`. |
| `projects/<name>/` | Small sites published to GitHub Pages (public). |
| `videos/` | Script and source of made videos. |
| `music/` | Optional music for local runs. |
| `wrangler.jsonc` | Cloudflare Worker and GitHub repository settings. |

## Documents

| File | Read it for |
|---|---|
| [RULES.md](RULES.md) | How an agent works here. Read first. |
| [PROFILE.md](PROFILE.md) | Who the user is. |
| [POWERS.md](POWERS.md) | How to load and use the tools. |
| [CAPABILITIES.md](CAPABILITIES.md) | Verified, documented and not possible. |
| [HANDOFF.md](HANDOFF.md) | Flow, branches, how to resume. |
| [SETUP.md](SETUP.md) | Deployment and testing. |
| [GOAL.md](GOAL.md) | Vision and rules for new powers. |
| [GAPS.md](GAPS.md) | Missing powers. |
| [WAITING.md](WAITING.md) | Planned projects, not started. |
| [WEAK_POINTS.md](WEAK_POINTS.md) | Agent mistakes not to repeat. |
| [HTML_RENDER.md](HTML_RENDER.md) | HTML render tools. |
| [EDITOR_ARCHITECTURE.md](EDITOR_ARCHITECTURE.md) | Video editor design. |
| [TOOLBOX_ARCHITECTURE.md](TOOLBOX_ARCHITECTURE.md) | How libraries reach the render page. |
| [SKILLS_ARCHITECTURE.md](SKILLS_ARCHITECTURE.md) | Skills inside the MCP. |
| [LIBRARY_MAP.md](LIBRARY_MAP.md) | Candidate libraries. |
| [MEDIA_IO_PROBLEMS.md](MEDIA_IO_PROBLEMS.md) | Upload and download problems (history). |

## Stock footage (`make_video`): Pixabay only

- Pixabay is the only stock-video provider. Pexels code and the Pexels API-key requirement have been removed.
- Add the GitHub repository secret `PIXABAY_API_KEY`.
- Local configuration uses the same name in `.env`.
- Search responses are cached for 24 hours. This follows Pixabay's API documentation.
- Videos are chosen from Pixabay's available renditions, preferring `medium` to avoid unnecessarily large downloads.
- `credits.txt` records the contributor and Pixabay source page for each selected clip.

## Voice and caption sync (Chatterbox engine)

`scripts/voice_chatterbox.py` makes each voice line in up to 5 takes and keeps the best one:

- Long inner silences are squeezed out (`squeeze_silence`).
- Takes that drag or babble are rejected (`too_long`), and takes where the speech check hears too little of the text are ranked lower (the render report lists these as `heard only N%`).
- Per-word times for `FX.captions` (the karaoke highlight) come from forced CTC alignment of the final audio (`ctc_align`), not from a separate transcription.
- The voice cache key is v3, so older cached lines are not reused.

`render_html` uses the engine from `main` unless `engine_ref` is given, so test a change to the voice or render scripts with `engine_ref: dev`. Very short videos use a single voice shard: `scripts/render_stages.py` accepts it whether it is unpacked into `out/parts/voice-0/` or straight into `out/parts/`.

## Branches

Work happens on `dev`. `main` is live and deploys to Cloudflare; only `ship` merges into it, and only when the checks pass.

## Privacy and costs

For a public repository, workflow logs, Releases, and generated videos are public. Use a private repository for private content, while accounting for the GitHub Actions quota. Do not place API keys or personal data in a video specification. Standard GitHub runner availability and free usage are subject to GitHub's current limits.
