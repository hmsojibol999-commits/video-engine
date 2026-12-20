# skill: telegram-bot (type: app, Telegram Bot API, webhook mode)

Use when: you touch bot webhooks, buttons/callbacks, sending messages, broadcasts, or the telegram client. Written 2026-12-20 from Telegram's Bots FAQ + Bot API docs/wrappers + Syrvexa-Core code. Not run live: 'not verified' until a test proves it.

## Method
1. Read app/telegram/client.py and the screen/handler you change. Reuse the existing client; do not write a second HTTP caller.
2. Test with fake tokens and fake updates only. Never call the real Telegram API from tests; never use a real token.
3. Say what a user sees, step by step, and what happens if Telegram sends the same update twice.

## Rules (what good engineers do)
- Webhook: set `secret_token` in setWebhook (1-256 chars, only A-Z a-z 0-9 _ -). Telegram then sends header X-Telegram-Bot-Api-Secret-Token on every request: compare it in constant time and reject (401/403) on mismatch. Missing secret in config = fail closed.
- Answer the webhook with 2xx fast, then work in the background. If you are slow or return an error, Telegram retries the same update: dedupe by update_id.
- Set `allowed_updates` to what the bot uses (message, callback_query, ...). Less noise, less work.
- callback_data is 1-64 BYTES (not characters). Keep short ASCII tags like `a:menu:x`. Treat incoming callback data as user input: validate it before routing.
- Always answer a callback_query (answerCallbackQuery) or the button keeps spinning.
- Message text max 4096 chars; split long text. If you use HTML parse_mode, escape user text, or one `<` breaks the send.
- Limits (approximate, from the Bots FAQ): about 1 message/second per chat, about 20/minute per group, about 30/second for bulk. Over the limit = HTTP 429 with `retry_after`: wait that long, then retry. For bulk, send through a queue at 30/s or less instead of reacting to 429s.
- Some errors must NOT retry: 403 (user blocked the bot) -> mark the user, stop; 400 -> fix the request.
- Bot token is a password: never in logs, URLs shown to users, or git.

## Syrvexa-Core facts (read in app/telegram/callback_validator.py, grep of client.py and broadcast.py)
- callback_validator accepts only `a:<action>:<arg>` with ASCII letters/digits/_/-, max 64 chars. Because it is ASCII-only, 64 chars = 64 bytes. TRAP: if you ever allow non-ASCII in actions/args, the 64-BYTE limit breaks and Telegram rejects the keyboard.
- client.py and broadcast.py already honour 429 retry_after with a bounded wait (_MAX_RETRY_WAIT) and retry only when safe. Keep it. TRAP: capped wait means a long flood wait can be cut short and the next call may 429 again.
- New central-bot button = add the action to KNOWN_ACTIONS in callback_validator AND to the router, else it is silently 'unknown_action'.
- Webhook route: app/api/webhooks.py (secret check + in-memory update_id dedupe), see skill backend-api.
- Flood/pause state is in process memory (one worker). Not shared if you add workers (not verified here).

## TEST (typical)
run_command repo=Syrvexa-Core setup python, pytest -q (callback tests, webhook secret tests). Cases: wrong secret -> 401; duplicate update_id -> handled once; callback_data over 64 bytes or bad format -> rejected, no crash.

## Sources (research)
- core.telegram.org/bots/faq (limits, broadcasting, 429 and 30 msg/s)
- Telegram Bot API setWebhook (secret_token, header name, allowed chars)
- Wrapper docs: tundra-connect Telegram wiki (callback_data is bytes, constant-time secret check), serejaris tg-bot-ops skill (retry_after rules, lost updates)
