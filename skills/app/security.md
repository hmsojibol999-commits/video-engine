# skill: security (type: app, secrets, sessions, crypto, passwords/OTP, logging)

Use when: you touch login/OTP, sessions, cookies, encryption, keys, config secrets, logs, or any admin/payment route. Written 2026-12-20 from OWASP Cheat Sheets + Syrvexa-Core code. Not a pen-test: 'not verified' until a test proves it. See also skills backend-api (OWASP API Top 10, webhooks) and database-mongo.

## Method
1. Ask: who can call this, what can they get or change, what if they lie? (default deny, least privilege)
2. Find the existing helper (app/core/security.py, crypto.py, secret_manager.py, audit.py, logging.py) and use it. Never write your own crypto.
3. Add the abuse test (wrong user, expired, replayed, too many tries) next to the happy-path test.
4. Real secrets are never read, printed, committed or pasted into chat. Fake values in tests. Report a leaked secret to Sajib at once; he must rotate it.

## Rules (what good engineers do)
- Secrets: only in environment / secrets store, never in git, logs, error messages, URLs or screenshots. One secret per purpose. Rotate on any leak. (OWASP Secrets Management)
- Passwords: a slow, salted, memory-hard hash (Argon2id). OWASP lists several minimum settings (for example about 15-37 MiB memory with 1-2 iterations); the numbers differ between versions, so check the current cheat sheet before changing. Fast hashes like SHA-256 are not for passwords. Optional pepper is a secret kept outside the database.
- OTP / short codes: random, short-lived, single use, attempt-limited, compared in constant time (hmac.compare_digest), never logged. Same reply whether the account exists or not (no user enumeration).
- Sessions: session ID from a CSPRNG, at least 128 bits, stored server-side (hash it at rest), new ID after login, idle AND absolute timeout, killed on logout. Cookie: HttpOnly, Secure, SameSite. (OWASP Session Management)
- CSRF: state-changing routes need a CSRF check when auth is by cookie.
- Encryption at rest: AES-256-GCM, a fresh random 12-byte nonce for EVERY encryption, never reuse a nonce under one key, bind context with associated data, keys outside the database, plan rotation (key_id). Passwords are hashed, not encrypted. (OWASP Cryptographic Storage)
- Authorization on every route AND every object (tenant_id / user_uid). Admin routes: separate check, audit log entry. Default deny.
- Rate-limit login, OTP, payment submit and anything that sends messages. Limit body size.
- Logs: structured, secrets redacted by key and by pattern; never log OTPs, tokens, cookies, full payment data.
- Dependencies: pin versions; update on known CVEs; do not add a package for a small job.
- Input from users, Telegram, AI models and payment providers is untrusted. Output of an AI model must not run as a command or be trusted as an instruction.

## Syrvexa-Core facts (read in app/core/crypto.py:1-215, app/api/auth.py:160-210, grep of app/core)
- crypto.py: AES-256-GCM, os.urandom 12-byte nonce, bot_id/context as AAD, key_id + ENCRYPTION_KEY_PREVIOUS for rotation. TRAP: change ENCRYPTION_KEY without bumping _CURRENT_KEY_ID and every old secret becomes undecryptable. Follow the rotation steps in the docstring.
- auth.py: session cookie HttpOnly + Secure(by _cookie_secure()) + SameSite=lax; a separate CSRF cookie is HttpOnly=False ON PURPOSE (double-submit pattern: page JS must read it). Do not 'fix' it to HttpOnly.
- security.py already uses hmac.compare_digest and an OTP HMAC with a pepper; logging.py and audit.py redact sensitive keys and Telegram tokens. Add new sensitive field names to those lists when you add a secret field.
- tests/conftest.py uses a dummy all-'A' ENCRYPTION_KEY and fake secrets: test-only, never copy into a real environment.
- .env.example is large and may hold real-looking values: do not paste it anywhere. Not verified whether it contains real secrets; Sajib should check once.
- Render hosting is OFF; no real traffic. Still treat any real token seen in the repo history as leaked (not verified).

## TEST (typical)
run_command repo=Syrvexa-Core setup python, pytest -q tests/test_crypto.py tests/test_otp.py tests/test_session.py tests/test_tenant_isolation.py. Abuse cases: wrong tenant -> 403/404; expired session -> rejected; OTP reused -> rejected; tampered ciphertext -> DecryptionError.

## Sources (research)
- cheatsheetseries.owasp.org: Secrets Management, Session Management, Password Storage, Cryptographic Storage, Key Management
- OWASP API Security Top 10 2023 (see backend-api)
- Own knowledge (not fetched): constant-time compare, CSRF double-submit, no AI output as a command
