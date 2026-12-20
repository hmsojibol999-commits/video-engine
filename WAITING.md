# WAITING (অপেক্ষার নোটবুক)

Projects the user plans but has NOT started. Not tasks, not running. The user picks one from here and says start; only then an agent calls `project_start`.
Rule for agents: when the user says he will do a project, add its name and one line here. Do not start it. Do not delete or rewrite his lines (see RULES.md 3b).

## Waiting

- Kaggle GPU rendering for frames (earlier plan, tasks 7-8). Paused by the user: a GPU probe stayed queued over 20 min on 2026-12-13, speed not measured. Source: HANDOFF.md, CAPABILITIES.md C.
- `later-upload-and-web-testing`: let a file from the user's phone reach the MCP, and test web pages that need voice. Planned earlier. Source: GAPS.md, HANDOFF.md.
- `voice-research`: research Claude's voice (added by the user 2026-12-13; next project, not started). User's intent: we build our own voice ourselves, not depend on others' voice models.
- `skills-addition`: STARTED 2026-12-13 (project skills-addition, project_start done). Remove this line when the project is done. Status 12-16: 10/12; measure (task 11) and docs/ship (12) left.

- `capcut-upgrade`: STARTED 2026-12-14 (project capcut-upgrade, user said yes). Remove this line when shipped and done. Status 12-16: CAPABILITIES A7 and TESTING say tests 19/19; no project state file found; real-phone tests pending.

- `engine-detail-upgrade` (written 2026-12-15, Sajib will say start/shuru later; plan saved in stage 'planning', NO editing yet). Goal: engine makes more detailed, sharper, character-rich videos. Do it BEFORE the Ep01 remake. Tasks: SVG/Lottie character pack + sharpness test; same-face test for AI images; skills `english-shorts` and `characters`; small gaps (seeded FX.scramble, gl_join 'blocked gsap.js', rembg in image, cartoon asset source); denser frame sheet and motion check; 30 vs 60 fps speed test; update CAPABILITIES/GAPS, check, ship.

- Leftovers from engine-final (shipped 2026-12-17, merge 0d2b906; not started): Ep02; Bangla voice; own-voice training; deterministic frame test; persistent job state; private delivery; LICENSE file.

## Note

- Only these two were found in the repo files (checked 2026-12-13). Other projects the user listed elsewhere are not here yet (not verified): he will tell them and an agent adds them.
- Small tool shortcomings stay in `GAPS.md`, not here.
