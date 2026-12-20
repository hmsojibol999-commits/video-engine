import assert from "node:assert/strict";
import test from "node:test";
import { runAnalyze, type AnalyzeIO } from "../analyze-flow.js";

test("compare mode dispatches both files and returns the report", async () => {
  const sent: unknown[] = [];
  const removed: string[] = [];
  const io: AnalyzeIO = {
    newId: () => "a".repeat(32),
    release: async () => ({ assets: ["compare.json", "after_frames.jpg"], body: "COMPARE ok\n" }),
    dispatch: async (_id, payload) => { sent.push(payload); },
    read: async () => new Uint8Array([1]),
    write: async () => {},
    remove: async (id) => { removed.push(id); },
    sleep: async () => {},
    now: () => 0,
  };
  const result = await runAnalyze(io, { job_id: "b".repeat(32), before: "https://example.com/old.mp4" });
  assert.deepEqual(sent, [{ source: { job_id: "b".repeat(32) }, before: { url: "https://example.com/old.mp4" }, mode: "compare" }]);
  assert.equal(result.status, "done");
  assert.equal(result.status === "done" && result.text, "COMPARE ok");
  assert.equal(removed.length, 1);
  await assert.rejects(runAnalyze(io, { job_id: "b".repeat(32), before: "nope" }));
});
