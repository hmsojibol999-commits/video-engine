# GOAL (আমাদের লক্ষ্য)

Why this MCP exists. Read it with `RULES.md`. Only the user (Sajib) changes this file.

## Vision

DocuVideo MCP is an all-in-one video toolbox that never stops growing. It is not a video-only niche tool and it is not finished. Like every big product it started small and keeps getting updates, new details and new powers, step by step, for a long time. Nobody built it in one day, so no agent should treat it as done or as small.

## The main idea: doors and windows, not houses

- We build ready-made parts (doors, windows, bricks): animation, 3D, charts, maps, text effects, transitions, sounds, voices, assets.
- We do NOT build ready-made houses: no video templates, no fixed layouts, no JSON video builder. Every video must still look like its own thing.
- Claude mixes the parts creatively. A part saves Claude's tokens (less code to write each time). It must never put Claude in a box.

## Principles

1. Token-cheap: a part is called in one line and documented in one line. Long guidance is read only when needed (see `TOOLBOX_ARCHITECTURE.md` once it exists). Tool text stays small (`budget.test.ts`).
2. Creativity stays free: custom HTML is always allowed. Parts are optional helpers.
3. Free by default: free and open licenses (MIT, Apache-2.0, BSD, CC0 and similar), no paid service, no credit card.
4. Honest: a part is listed as working only after a real test. Otherwise write 'not verified'.
5. Small safe steps on `dev`; `check` before `ship`; checkpoint after each chunk.

## Rules for adding a library or power

A library or power is added only if all of these are true (check, do not guess):

- License is free and allows our use (note it in `LIBRARY_MAP.md`).
- Works offline inside the render page (the page has no internet).
- Can be driven by `seek(t)` as a pure function of t. No CSS animation, `setTimeout` or `requestAnimationFrame`.
- Has one wrapper (`FX.<name>`), one line in the docs, and one test.
- Does not slow every video: heavy libraries load only when used.

## The growth loop

- `GAPS.md` (what is missing) and `LIBRARY_MAP.md` (candidate libraries) feed new batches.
- Each batch is a small project: add, document in one line, test, checkpoint.
- The user picks the next batch; the agent proposes it with a short reason.

## Not goals

- Templates, fixed designs, or cutting Claude's freedom.
- Paid tools or services.
- Finishing: the goal is to keep updating.
