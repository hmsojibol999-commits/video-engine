# skill: testing-pytest-ci (type: app, Python/FastAPI tests + GitHub CI)

Use when: you write or fix tests, a fixture, or CI for a Python app. Written 2026-12-20 from FastAPI/pytest guides + Syrvexa-Core tests and ci.yml. Not run live: 'not verified' until the command is run.

## Method
1. Run the tests FIRST (run_command repo=<name> setup python, pytest -q) and read the first real error, not the last. Count: pass / fail / error are three different things.
2. Bug fix = write the failing test first, see it fail, fix, see it pass. A test that never failed proves nothing.
3. Show the command and exit code before saying 'works'. Not run = 'not verified'.
4. Change the code or the test, never both blindly: decide which one is wrong by reading the code's intent (docstring, HANDOFF, git log).

## Rules (what good engineers do)
- Fast, offline, deterministic: no real network, no real Telegram/AI/payment calls, no real DB URI, no sleeping on the clock. Fake secrets only.
- Fake the outside, not your own logic. In FastAPI use `app.dependency_overrides[dep] = fake` (clear it after each test or it leaks between tests). Use patching only for things that are not dependencies.
- Sync routes: `TestClient(app)` (use `with` so startup/shutdown run). Async behaviour: `httpx.AsyncClient(transport=httpx.ASGITransport(app=app))` + pytest-asyncio.
- pytest-asyncio strict mode (default): async tests need `@pytest.mark.asyncio`, async fixtures need `@pytest_asyncio.fixture`. Missing marker = test silently not awaited or errors.
- Global state (rate limiters, caches, module singletons) must be reset between tests (autouse fixture), or tests pass alone and fail together.
- One behaviour per test, name says what and when. Test the edges: empty, too long, duplicate, wrong secret, wrong tenant.
- Do not delete or loosen a test to make CI green. If a test is stale, say why in one line and update it to the new behaviour.
- A race (two writes at once) cannot be proven with a mock: needs a real mongod, else say 'not verified'.
- CI: pin versions, one job, timeout, `compileall` + import the app + pytest. Ship only with green CI on the same commit.

## Syrvexa-Core facts (read in tests/conftest.py, tests/test_otp.py, tests/test_expiry.py, ci.yml, requirements-dev.txt)
- conftest.py sets fake env with os.environ.setdefault (ENV=development, 48-char secrets, localhost Mongo, fake bot token). Keep it; it runs before app import.
- TRAP: many tests use fixtures `patch_database` and `patch_telegram` that are NOT in conftest.py now (47 errors). They are used like `patch_database['slots'].docs.append({...})` = a fake DB whose collections hold a `.docs` list. Before rebuilding them, read EVERY test that uses them and derive the needed API from the calls. Do not guess.
- TRAP: rate limiters in app/core/ratelimit.py are module singletons; test_otp.py clears them with an autouse fixture. New auth tests need the same.
- TRAP: slot code moved to `_deprecated_slots`; old slot tests are stale (read the current code first). `test_development_allows_short_secrets` fails because config enforces 32+ chars even in development: decide from the config docstring which side is intended; ask Sajib if unclear.
- ci.yml: ubuntu-24.04, Python 3.11, `pip install -r requirements-dev.txt`, compileall, `import app.main`, `pytest -q`. pytest 8.3.3 + pytest-asyncio 0.24.0, no pytest.ini seen (strict mode).

## TEST (typical)
run_command repo=Syrvexa-Core ref=dev setup python: `pytest -q -x --tb=short`, then the full `pytest -q`. Report: passed / failed / errors numbers and exit code.

## Sources (research)
- FastAPI docs/guides on TestClient, dependency_overrides, async tests (httpx ASGITransport), clear overrides after tests
- oddbird.net 'Testing FastAPI Applications' and the gitconnected 'Testing FastAPI the Right Way' (dependency_overrides over monkey-patching)
- pytest-asyncio docs knowledge (strict mode markers): from own knowledge, not fetched
