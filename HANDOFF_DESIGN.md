# HANDOFF_DESIGN: keep full context, cut the startup cost (Sajib 12-16)

RULE FROM SAJIB: quality must NOT drop. Keep Sonnet. No fact is deleted. We only change WHEN a fact is loaded.
Sessions on free accounts end after 1-2 min of work, so the startup read must be small and a new agent must still understand everything.

## H1 measurements (chars, measured 12-16 on dev d333464; 1 token is about 3-4 chars, Bangla more)

| Item | Chars | Read when |
|---|---|---|
| CAPABILITIES.md | 42813 | by INDEX range only (L2) |
| FINAL_PLAN.md | 20710 | only the stage in NEXT (L2) |
| HANDOFF.md | 10761 | L2 |
| GAPS.md | 9655 | L2 |
| RULES.md | 8222 | L2, by search |
| WEAK_POINTS.md | 5732 | L2 |
| all *.md in root | 160214 | never whole |
| AGENT_CARD.md | 1861 | L0, every session |
| POWERS.md | 2415 | shown by resume (first 2600) |
| cloudflare/skills.ts (29 skills) | 48007 | each skill 650-2350 chars; read only the skills the task names |
| cloudflare/toolbox-doc.ts | 19507 | already split into small list_toolbox parts |
| project_resume output | about 14000 (ESTIMATE, not exact) | EVERY session start |

What project_resume dumps today: PROFILE + AGENT CARD + POWERS + full plan (up to 6000) + 35-40 task lines + session notes (up to 25) + report + decisions + log + commits + CI. This is the biggest fixed cost. Docs and skills are NOT the problem as long as they are read by range.

## Layers (agreed with Sajib)

- L0 (every session, target <= 4000 chars after resume): who Sajib is, project goal in 3 lines, last result, NEXT task card, guards, last 3 decisions WITH WHY.
- L1 (task card inside NEXT): MUST-READ list = skills by name, files with line ranges, traps. Skills stay mandatory; only the named ones are read.
- L2 (full docs): search or line range only. Nothing is removed.

## Proof before code (new agent's first reply)
One short block: files + skills read, NEXT in own words, the trap it will avoid. No block = no code. If it is wrong, Sajib or the checkpoint note corrects it before damage.

## Tasks (in project plan)
- H1 measure: DONE (this file).
- H2 L0 card + task-card format. Without any Worker change: keep plan field <= 800 chars (pointer to FINAL_PLAN stage), session notes <= 10 lines, report <= 600 chars, NEXT = task card. Worker 'lite resume' option (cloudflare/project-tools.ts) is optional, needs ship + connector refresh: decide later.
- H3 skill digests: 10-15 lines each in list_toolbox (digest default, full on request). Keep the full text.
- H4 dedupe POWERS / CAPABILITIES / AGENT_CARD without losing a fact; decisions carry WHY; add TRAPS.md (what breaks what, what not to touch).
- H5 cold-start test: fresh chat, only 'continue project mcp'. Check: proof block present, right NEXT, right skills, tokens measured. Fix the card if it fails.

## Not verified / unsure
- project_resume size is an estimate. H5 should measure it for real.
- A smaller model would save limit, but Sajib rejected it: do not suggest it again.

## Task card format (use in NEXT / checkpoint note, <= 300 chars)
`T<id>: <goal>. READ: skill <name>; <file>:<lines>. DO: <exact step>. TRAP: <one risk>. TEST: <command>. COMMIT: <file>.`

## Facts moved out of session notes (so notes can stay short; nothing lost)
- Licence: Fish S2 and Breeze TTS 2 are non-commercial (do not use). Chatterbox MIT. UTMOS22 strong MIT (SpeechMOS).
- window.SFX plays sfx: do not also pass sfx.
- Ep01 first, Ep02 later. 9:16 safe area: bottom y<=1594, top >=192; captions top 1360.
- English voice first, CPU only, free/open only. Bangla voice postponed (do not bring it up). Kaggle/GPU dropped.
- Order: light work first; HEAVY (renders, long voice) last in ONE batch. Render-touching code stays OFF-by-default until live proof.
- Ship rule: no ship until the work is complete; ship tested parts; then slow tests; then ship those (tasks 9 and 25 are blocked by this).
- No questions: take the default and record it as a decision. Stop only for money, deleting user data, public links, GPU/paid.
- Needs Sajib (not blocking): A/B listening, ship yes, connector refresh, real phone clips (capcut pending tests).
- Sajib has about 10 Gmail accounts and switches chats when a limit ends; sessions can end after 1-2 minutes. Checkpoint before each task and after each chunk.

## H5 cold-start result (12-16)
- Chat started with only 'continue project mcp'. Agent did project_resume, read AGENT_CARD, POWERS, TRAPS, skill:agent-efficiency, stated proof (files, NEXT, trap) before any code, verified H4 by check (PASS), checkpointed. Pinned command works.
- Token count: NOT measured (unsure).
- Miss: it did not know repo_read/check names until tool_search; POWERS section 1 covers it.

## Task order (Sajib 12-16: light first, heavy last)
WHY: light tasks need no long test, the agent verifies alone (check, unit test, reading), so they cost fewer tokens and can be shipped early.
LIGHT (do first, in this order): 19 gateway design, 23 skills from shotcraft, 24 skills batch 2, 20 gateway build + unit tests, 22 pixelfx, 26 render duration script, 21 gateway cost test, 33 docs true, 27, 28.
HEAVY (last, ONE batch): 15 audio verify, 16 voice styles, 17 live voice length, 18 music+sfx, 29-32 renders and live proof, then 34 ship, 35 final.
Blocked tasks 9 and 25 (ship) stay until all work is complete (Sajib).
