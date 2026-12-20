import assert from "node:assert/strict";
import test from "node:test";
import { GUARD_WINDOW_MS, NOT_VISIBLE_MS, findDuplicate, remember, renderKey, type Started } from "../job-guard.js";

const T0 = 1_000_000;

test("same input gives the same key, any change gives another", async () => {
  const a = await renderKey("payload", "dev", false);
  assert.equal(a, await renderKey("payload", "dev", false));
  assert.equal(a.length, 64);
  assert.notEqual(a, await renderKey("payload2", "dev", false));
  assert.notEqual(a, await renderKey("payload", "main", false));
  assert.notEqual(a, await renderKey("payload", "dev", true));
  assert.notEqual(a, await renderKey("payload", undefined, false));
});

test("running duplicate returns the old job id", async () => {
  const s: Started = new Map();
  remember(s, "k", "job1", T0);
  assert.equal(await findDuplicate(s, "k", T0 + 5000, async () => "in_progress"), "job1");
  assert.equal(await findDuplicate(s, "k", T0 + 5000, async () => "queued"), "job1");
});

test("finished or failed run does not block a new render", async () => {
  const s: Started = new Map();
  remember(s, "k", "job1", T0);
  assert.equal(await findDuplicate(s, "k", T0 + 5000, async () => "completed"), null);
  assert.equal(s.size, 0, "entry is removed");
});

test("run not listed yet counts as running only for a short time", async () => {
  const s: Started = new Map();
  remember(s, "k", "job1", T0);
  assert.equal(await findDuplicate(s, "k", T0 + 10_000, async () => null), "job1");
  assert.equal(await findDuplicate(s, "k", T0 + NOT_VISIBLE_MS + 1, async () => null), null);
});

test("status lookup error does not block", async () => {
  const s: Started = new Map();
  remember(s, "k", "job1", T0);
  assert.equal(await findDuplicate(s, "k", T0 + 1000, async () => { throw new Error("github down"); }), null);
});

test("unknown key and old entries are ignored", async () => {
  const s: Started = new Map();
  assert.equal(await findDuplicate(s, "nope", T0, async () => "queued"), null);
  remember(s, "k", "job1", T0);
  assert.equal(await findDuplicate(s, "k", T0 + GUARD_WINDOW_MS + 1, async () => "queued"), null);
  assert.equal(s.size, 0);
});

test("the list stays small", () => {
  const s: Started = new Map();
  for (let i = 0; i < 300; i++) remember(s, `k${i}`, `j${i}`, T0 + i);
  assert.ok(s.size <= 200);
  assert.ok(s.has("k299"));
});
