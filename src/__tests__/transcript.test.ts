import assert from "node:assert/strict";
import test from "node:test";
import { isQuotaError, parseWhisper, planChunks, transcribeChunks } from "../transcript.js";

test("short file is one chunk", () => {
  assert.deepEqual(planChunks(40, []), [{ start: 0, end: 40 }]);
});

test("long file is cut inside silences near the target", () => {
  const plan = planChunks(200, [{ start: 58, end: 62 }, { start: 118, end: 122 }]);
  assert.equal(plan.length, 3);
  assert.equal(plan[0].end, 60);
  assert.equal(plan[1].end, 120);
  assert.equal(plan[2].end, 200);
  assert.ok(plan.every((c) => c.end - c.start <= 90));
});

test("no silence: cut at the target, never longer than max", () => {
  const plan = planChunks(300, []);
  assert.ok(plan.every((c) => c.end - c.start <= 90));
  assert.equal(plan[plan.length - 1].end, 300);
});

test("parseWhisper moves times by the chunk start and keeps confidence", () => {
  const r = parseWhisper({ segments: [{ start: 0, end: 2, avg_logprob: -0.2, no_speech_prob: 0.01, words: [{ word: " hello", start: 0.1, end: 0.5 }, { word: "world", start: 0.6, end: 1.0 }] }] }, 60);
  assert.deepEqual(r.words.map((w) => [w.text, w.start]), [["hello", 60.1], ["world", 60.6]]);
  assert.equal(r.segments[0].avgLogprob, -0.2);
  assert.equal(r.segments[0].start, 60);
});

test("parseWhisper ignores broken words and accepts the text key", () => {
  const r = parseWhisper({ segments: [{ start: 0, end: 1, words: [{ text: "ok", start: 0, end: 0.3 }, { word: "bad" }, null] }] }, 0);
  assert.equal(r.words.length, 1);
  assert.equal(r.words[0].text, "ok");
});

test("quota error stops further chunks and is flagged", async () => {
  let calls = 0;
  const t = await transcribeChunks([{ start: 0, end: 60 }, { start: 60, end: 120 }, { start: 120, end: 180 }], async (_c, i) => {
    calls++;
    if (i === 0) return { segments: [{ start: 0, end: 1, words: [{ word: "a", start: 0, end: 0.5 }] }] };
    throw new Error("4006: you have used up your daily free allocation of neurons");
  });
  assert.equal(calls, 2);
  assert.equal(t.words.length, 1);
  assert.equal(t.failedChunks.length, 2);
  assert.ok(t.failedChunks.every((f) => f.quota));
});

test("other errors are recorded but later chunks still run", async () => {
  const t = await transcribeChunks([{ start: 0, end: 60 }, { start: 60, end: 120 }], async (_c, i) => {
    if (i === 0) throw new Error("bad audio");
    return { segments: [{ start: 0, end: 1, words: [{ word: "b", start: 0.2, end: 0.4 }] }] };
  });
  assert.equal(t.failedChunks.length, 1);
  assert.equal(t.failedChunks[0].quota, false);
  assert.equal(t.words[0].start, 60.2);
});

test("isQuotaError", () => {
  assert.ok(isQuotaError(new Error("429 Too Many Requests")));
  assert.ok(!isQuotaError(new Error("decode failed")));
});
