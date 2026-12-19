# skill: database-mongo (type: app, MongoDB + Motor)

Use when: you touch collections, indexes, queries, counters, slots, payments, or any write that must not double-run. Written 2026-12-19 from MongoDB docs/forums + Syrvexa-Core code. Not run live: 'not verified' until a test proves it.

## Method
1. Read the existing collection code and its index function first (app/core/database.py in Syrvexa-Core).
2. Say how the write behaves if it runs twice, or two at once. If unsure, it is a bug.
3. Test with a real MongoDB on the runner only when the claim needs it (races, unique index). Else unit-test the logic.

## Rules (what good engineers do)
- A write to ONE document is atomic. Put data that changes together into one document; use references for unbounded or independent data. Do not rely on transactions to fix a weak schema (they cost more).
- Index what you filter/sort on. Compound index order: equality fields first, then sort, then range (ESR). Each index slows writes and uses memory: add only for a real query; check with explain().
- Uniqueness = a unique INDEX, never 'find then insert' in code.
- Counters, stock, slots, state changes: ONE atomic update with the condition inside the filter (find_one_and_update with `{_id, status:'free'}` then check the result is not None). Never read, decide in Python, then write.
- Upsert is NOT fully race-proof: two upserts can both try to insert and one gets DuplicateKeyError (MongoDB JIRA SERVER-14322). Needs a unique index on the filter fields, then catch DuplicateKeyError and retry once as a plain update.
- Every query on tenant data includes tenant_id / user_uid (tenant isolation). A missing filter = data leak.
- Use TTL indexes (expires_at) for OTP/sessions. TTL cleanup is not instant (runs about once a minute): check expires_at in code too.
- Store datetimes as timezone-aware UTC. Never store secrets in plain text.
- Limit result size (projection + limit). No unbounded find().to_list.

## Syrvexa-Core facts (read in app/core/database.py:110-150, 277-286; grep of app/)
- Motor client: maxPoolSize=10, serverSelectionTimeoutMS=5000, retryWrites=True, tz_aware=True. Keep; Atlas free tier is small.
- Code already catches DuplicateKeyError explicitly (admin.py, dashboard.py, payments.py) and uses find_one_and_update for user upsert and slots. Follow that pattern.
- TRAP: `_safe_create_index` only logs a warning on OperationFailure. If a unique index fails to build (for example old duplicate data), the app still starts WITHOUT that protection. After any index change, check the log line 'Could not create index'.
- TRAP: an existing index with the same name and different options stays in effect: changing unique/ttl options needs a drop first (ask before dropping anything).
- TRAP: slots were moved to `_deprecated_slots`; old slot tests are stale (task 11). Read the code before trusting a test.
- No hosting now: use fake data only; never point tests at a real Atlas URI.

## TEST (typical)
run_command repo=Syrvexa-Core setup python, pytest -q tests/test_slot_race.py (and the DB test you add). Show the exit code. A race test needs a real mongod: say 'not verified' if run with a mock.

## Sources (research)
- mongodb.com/docs/manual/data-modeling/best-practices (embed vs reference, indexes, atomic single-document writes, transactions cost)
- jira.mongodb.org SERVER-14322, SERVER-10350 and mongodb.com community forum 'correct way to do an upsert' (upsert + DuplicateKey race, retry)
