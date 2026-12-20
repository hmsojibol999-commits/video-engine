# skills/app (type: app)

For repos typed `app` in registry/repos.json. Only what Claude cannot know alone about THIS setup.

- Read the repo's HANDOFF.md first (most repos have one), then README.md. They hold the owner's decisions; do not redo them.
- Work on `dev`, never `main`. Edit with gh_commit/repo_commit on dev, run with run_command (repo=<name>, ref=dev).
- Python apps and bots: run_command setup python. Install requirements.txt (+ requirements-dev.txt), run pytest. Fake secrets only; copy .env.example, never use real keys.
- Node/TypeScript apps: setup node. npm ci, then build and lint.
- Android and Flutter apps: the repo's own workflow builds the APK. Read the result with gh_runs / actions. Not verified: building an APK inside run_command.
- No live hosting anywhere (Sajib 12-19). Nothing is deployed; testing on the runner is enough.
- Before telling Sajib it works: show the command and its exit code. If not run, say 'not verified'.
- Skills for app repos (read the one that fits with repo_read skills/app/<name>.md; ref dev/main): backend-api (FastAPI, webhooks, OWASP API), database-mongo (atomic writes, upsert race, indexes), telegram-bot (webhook secret, limits, callbacks), testing-pytest-ci (pytest, fixtures, CI), security (secrets, sessions, crypto, OTP, logs). Written from web research + Syrvexa-Core code; not run live. list_toolbox does not list them yet (Worker reads only built-in skills).
