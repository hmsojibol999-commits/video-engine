# MEDIA IO PROBLEMS (project media-io-and-briefing, seen 2026-12-14)

Source: a real chat with Sajib (media-test1 edit tests). Plan and order live in the project (`project_resume`). Nothing here is built yet.

## A. Upload
1. A file attached in the Claude chat stays in the chat sandbox. The MCP (Cloudflare Worker + GitHub runner) takes text up to 60 KB per call; the sandbox network has no uploads.github.com and no GitHub token. A screenshot could be seen but not passed to the engine. A video attached in chat: not verified.
2. GitHub release page upload is many steps on a phone (new tag, attach, Save draft not Publish). Sajib dislikes it.
3. Tag problems: two drafts had the same tag media-test1, so `edit_media` cannot pick the screenshot (it takes the first). Tag must be lowercase `media-...`; a typo gives 'No draft'.
4. `edit_media` sees only DRAFT releases; a Published release is invisible. No release-list tool; `run_command` has no GitHub token; the unauthenticated API shows only published releases and hit a rate limit.
5. Termux path (`termux_upload.sh`) never verified on the phone; too heavy for him.
6. Big files: GitHub allows 2 GiB per asset (docs, not tested). Over 100 MB, HEVC and size limits end to end: not verified.

## B. Delivery
7. Results stay in the private draft; fetch only with Termux (`termux_get.sh`) or a GitHub login. No tap link.

## C. Claude forgets
8. Every new chat Claude must rediscover the tools: deferred tools need `tool_search` (edit_media, repo_commit, command_result were not loaded at first) and the rule files take several calls. Sajib has to repeat what the MCP can do.
9. Claude cannot wait: after each job Sajib types 'dekho'; the `edit_media` result has no wait.

## D. Engine
10. Subtitle font has no Latin glyphs (English words in subs drew as boxes).
11. `skill:video-editing` gives no per-type fx power ranges (punch 0.01-0.5, shake 1-80, glitch 1-40): two failed jobs.
12. Frame sheet samples fixed times, so shake and glitch windows were missed; crosswarp mid-blend not seen.
13. `analyze_media` cannot check a result inside a private draft.

## Verified facts for the fix (2026-12-14)
- gdown 6.5.2 on a runner: 499 MB public Drive file in 9 s (md5 ok); Sajib's own file (21.4 MB, mp4 h264 1280x720 24 fps aac, 129.5 s) in 3 s. No `--fuzzy`: cut the id out of `/file/d/<id>/`.
- Not verified: his files over 100 MB, edit jobs on the Drive clip, Drive throttling, published-release lookup.

## Plan order
Task 1 docs (this file) -> 2 POWERS.md briefing -> 3 import by link -> 4 media ids -> 5 result link -> 6 big-file test -> 7 wait + frame sheet -> 8 engine fixes -> 9 docs, ship, real test.
