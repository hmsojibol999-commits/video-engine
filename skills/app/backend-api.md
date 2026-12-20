# skill: backend-api (type: app, FastAPI)

Use when: you add or change FastAPI routes, webhooks, middleware, settings. Written 2026-12-19 from web research + the Syrvexa-Core code. Not run live: 'not verified' until a test proves it.

## Method
1. Read the route and its tests first. Say what 'done' means as a command + exit code.
2. Keep the repo's structure (Syrvexa-Core = modular monolith). Do not reorganise unasked.
3. Smallest change. Run pytest on dev (fake secrets) before saying it works.

## Rules (what good engineers do)
- async route = no blocking call inside (time.sleep, requests, sync SDK, big CPU loop). Sync SDK: use a plain `def` route or asyncio.to_thread. CPU-heavy work: a separate worker, not the request process.
- Pydantic models for input AND output. Raise ValueError in a validator = clean 422. Never return the raw DB document: send only the fields the caller may see (OWASP API3).
- Auth and ownership go in Depends, one place. Every query that touches an object is scoped by tenant_id / user_uid (OWASP API1, the #1 API bug).
- Limit body size and rate on public routes (OWASP API4). If a user can send a URL, validate the host (SSRF, API7).
- Data from third-party APIs (AI providers, Telegram, payments) is untrusted: validate it before use (API10).
- Production: no --reload; one worker on a small host; security headers in ONE middleware; cheap /health; behind a proxy set proxy headers or the client IP is lost.
- Docs/openapi: do not leave forgotten or debug routes online (API9).

## Webhooks (providers deliver AT LEAST once, may repeat or arrive out of order)
1. Check secret/signature FIRST, on the raw body, with constant-time compare. Timestamped signature: reject outside ~5 min.
2. Answer 2xx fast; do the work in the background.
3. Dedupe by event id in durable storage (unique key, same transaction as the effect). Memory dedupe is only a first filter.
4. A bad or duplicate event still gets a fast, boring reply. Never log the secret.

## Syrvexa-Core facts (read in app/api/webhooks.py:376-406)
- Central webhook already: constant_time_equals on the secret header, body size limit, in-memory `_seen_recently` dedupe, BackgroundTasks. Keep this pattern.
- TRAP: in-memory dedupe and BackgroundTasks are lost on restart; fine for 1 worker, not a durable guarantee. Money events must use the DB (see test_payment_idempotency).
- TRAP: handler errors are only logged (try/except in _handle_central_update): a bug there is silent. Test it.
- TRAP: `python`-style blocking calls inside `async def` freeze every request. Search for time.sleep/requests before shipping (none found in the last search).

## TEST (typical)
wrong secret -> 401; same update_id twice -> handled once; oversized body -> rejected; run: run_command repo=<repo> setup python, pytest -q. Show exit code.

## Sources (research)
- github.com/zhanymkanov/fastapi-best-practices (async vs sync, Pydantic, dependencies)
- render.com/articles/fastapi-production-best-practices (workers, proxy, headers, health)
- owasp.org/projects/api-security-project (API Security Top 10 2023)
- dev.to Stripe webhook idempotency posts (at-least-once, unique event id)
