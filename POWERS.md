# POWERS (project_resume shows the first 2600 chars: keep this file shorter)

All DocuVideo tools are DEFERRED: call `tool_search` first; parameter names come only from its result.

## 1. Load (verified 2026-12-14)

- "DocuVideo project resume" -> project_resume, project_start, project_checkpoint
- "repo_read repo_commit repo_search repo_outline gh_read" -> repo_read, repo_commit, repo_search, repo_outline, gh_read, gh_tree, gh_repos, gh_runs, gh_run_workflow, gh_commit, gh_create_repo
- "ship check edit_media command_result" -> ship, check, edit_media, command_result, run_command, repo_commit, analyze_media, render_html, check_render
- "render_html make_video wait_render list_toolbox screenshot find_asset" -> those + make_image
- Not loaded by any query yet: actions, kaggle, repo_git, get_html_prompt, list_presets.

## 2. Use

- Memory, limit safety, ship rule: AGENT_CARD. Repo tools: repo_read / repo_search / repo_outline (ref dev), repo_commit (check:true also tests), check, ship.
- run_command + command_result (wait_seconds max 50; grep/tail/head read the full log). Render image: `docker run ghcr.io/hmsojibol999-commits/docuvideo-render:dev` (setup none); jpg/png written to $CLAUDE_OUT come back as images.
- Videos: render_html, make_video, wait_render, make_image, find_asset, screenshot, list_toolbox. After a render run analyze_media with the full 32-hex job_id.
- Sajib's clip: edit_media action list|import|start|result|delete. Read `list_toolbox` topic `skill:video-editing` first. `result` waits up to 50 s itself: if it says in_progress, call it again. mode share = PUBLIC link: ask first.

## 3. Pitfalls

- Upload = Drive link: import payload {"url":"<Drive link, Anyone with the link>","name":"clip.mp4"} (works through the Worker, tested 2026-12-14). Chat attachments cannot reach the MCP.
- Media ids: drafts and published media-... both work; two releases with one tag give an error naming both. Delete works on drafts only.
- fx power: punch 0.01-0.5, shake 1-80, glitch 1-40.
- Captions: a line with Bangla + English is drawn by Chromium (clean, needs the shipped build); Bangla-only or English-only lines use drawtext.
- run_command that prints nothing can show 'Publish output 400' although the commit is pushed. (Short job ids fail: AGENT_CARD Guards.)
- Trust CAPABILITIES.md section A; never redo committed work.
