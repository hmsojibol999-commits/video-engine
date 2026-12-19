# TRAPS (what breaks what, what not to touch). Read the lines that match the file you change. Add one line when a new trap is found: what, effect, source.

## Skills and tool text (Worker)
- cloudflare/skills.ts: src/__tests__/skills.test.ts reads each entry by exact layout (2-space key, 4-space when and body, body in backticks). A different layout lowers the found count and fails. Body max 2200, when max 140, no backticks and no ${ inside a body. Adding a skill: raise SKILL_COUNT on purpose.
- cloudflare/skill-digests.ts (H3): keys must be real skill names; digest 150-1300 chars; footer must point to skill:<name>:full. A skill with no digest must have a body of 1100 chars or less (it is served whole).
- cloudflare/toolbox-doc.ts: the 10 part markers in toolbox-parts.ts must exist in this order in the guide. Renaming a heading there breaks list_toolbox parts (skills.test.ts checks it).
- Tool descriptions cost tokens in every chat: budget.test.ts must stay green. Any change in cloudflare/*.ts is NOT live until ship + Sajib's connector refresh.
- project_resume shows only the first 2600 chars of POWERS.md (cloudflare/project-tools.ts): keep POWERS.md under that, put long text elsewhere.

## Tests and checks
- package.json test lists test files by name: a new test file that is not listed never runs (WEAK_POINTS 12-16). After adding one, see the test count go up.
- check (typecheck+build+test) does NOT compile Python or shell: run python3 scripts/preflight.py or py_compile / bash -n before a real run.
- run_command pushes start no CI: the last commit goes through repo_commit before a ship.

## Editing
- repo_commit edits: copy the exact old text from a fresh read; keep the anchor line and its newline in the new text; read the diff (WEAK_POINTS: lost anchors, glued lines).
- main is locked: work on dev only.

## Render and voice
- Render-touching code (new env flags) stays OFF until a live render proves it. REPORT_V2 and MEDIA_CHECK are set to 1 in render-html-sharded.yml (proved 2026-12-17); MIX_V2 stays OFF. Preview/single-runner render-html.yml does not set them.
- The runner is fresh for every run_command: render + checks + frame sheet in ONE command, mount -v "$CLAUDE_OUT":/o; save REPO=$PWD before any cd.
- 9:16 pages: pass width 1080 and height 1920; the page needs DURATION and seek (else false OFF SCREEN findings).
- Long job: import check with set -e first; heavy work goes last, in one batch.
