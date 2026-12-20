import assert from "node:assert/strict";
import test from "node:test";
import { earLines, runAnalyze, sibling, type AnalyzeIO, type Rel } from "../analyze-flow.js";

const ID = "a".repeat(32);

/** A fake runner: a dispatched run publishes its release at once. */
function fake(options: { whisper?: AnalyzeIO["whisper"]; chunks?: number; heard?: string }) {
  const files = new Map<string, Map<string, string>>();
  const bodies = new Map<string, string>();
  const dispatched: string[] = [];
  const sent: any[] = [];
  const words = (text: string) => text.split(" ").map((w, i) => ({ text: w, start: i, end: i + 0.5 }));
  const io: AnalyzeIO = {
    newId: () => ID,
    release: async (id): Promise<Rel | null> => files.has(id) ? { assets: [...files.get(id)!.keys()], body: bodies.get(id) ?? "" } : null,
    dispatch: async (id, payload: any) => {
      dispatched.push(payload.mode);
      if (payload.mode === "measure") {
        const chunks = Array.from({ length: options.chunks ?? 1 }, (_, i) => ({ file: `c${i}.mp3`, start: i * 60, end: i * 60 + 60 }));
        files.set(id, new Map([["report.json", "{}"], ["chunks.json", JSON.stringify(chunks)], ...chunks.map((c) => [c.file, "x"] as [string, string])]));
        bodies.set(id, "file: m | 3 s\nFINDINGS: none\nimages: ");
      } else if (payload.mode === "ear") {
        sent.push(payload);
        files.set(id, new Map([["ear.txt", "line 0: level -20 dB"]]));
      } else {
        const name = payload.mode === "fallback" ? "transcript.json" : "second.json";
        files.set(id, new Map([[name, JSON.stringify({ words: words(options.heard ?? "one two three") })]]));
      }
    },
    read: async (id, name) => new TextEncoder().encode(files.get(id)!.get(name)!),
    write: async (id, name, text) => void files.get(id)!.set(name, text),
    remove: async (id) => void files.delete(id),
    whisper: options.whisper,
    sleep: async () => undefined,
    now: () => 0,
  };
  return { io, files, dispatched, sent };
}

const answer = (text: string) => async () => ({ words: text.split(" ").map((w, i) => ({ word: w, start: i, end: i + 0.5 })) });

test("clean file: Cloudflare transcript, no second model, temp release removed", async () => {
  const f = fake({ whisper: answer("one two three") });
  const result = await runAnalyze(f.io, { url: "https://x/a.mp3", script: "One two three." });
  assert.equal(result.status, "done");
  assert.match((result as { text: string }).text, /Cloudflare[\s\S]*3\/3 words; 0 fault/);
  assert.deepEqual(f.dispatched, ["measure"]);
  assert.equal(f.files.size, 0);
});

test("quota error switches to the fallback and says so", async () => {
  const f = fake({ whisper: async () => { throw new Error("4006: daily neuron quota"); } });
  const result = await runAnalyze(f.io, { url: "https://x/a.mp3" });
  assert.match((result as { text: string }).text, /faster-whisper small\.en[\s\S]*quota used up/);
  assert.deepEqual(f.dispatched, ["measure", "fallback"]);
  assert.equal(f.files.size, 0);
});

test("a fault is checked by the second model", async () => {
  const f = fake({ whisper: answer("one three"), heard: "one three" });
  const result = await runAnalyze(f.io, { url: "https://x/a.mp3", script: "one two three" });
  assert.match((result as { text: string }).text, /missing 'two' \(2nd model agrees\)/);
  assert.deepEqual(f.dispatched, ["measure", "second"]);
});

test("long files are transcribed over several calls", async () => {
  let calls = 0;
  const f = fake({ chunks: 14, whisper: async () => { calls++; return { words: [{ word: "hi", start: 0, end: 1 }] }; } });
  const first = await runAnalyze(f.io, { url: "https://x/a.mp3" });
  assert.deepEqual(first, { status: "running", id: ID, step: "transcribing" });
  const second = await runAnalyze(f.io, { url: "https://x/a.mp3", id: ID });
  assert.equal(second.status, "done");
  assert.equal(calls, 14);
  assert.deepEqual(f.dispatched, ["measure"]);
});

test("ear option: lines from the heard words go to an ear run and its report is added", async () => {
  const f = fake({ whisper: answer("one two three") });
  const result = await runAnalyze(f.io, { url: "https://x/a.mp3", ear: "basic" });
  assert.match((result as { text: string }).text, /EAR REPORT[\s\S]*line 0: level -20 dB/);
  assert.deepEqual(f.dispatched, ["measure", "ear"]);
  assert.equal(f.sent[0].models, false);
  assert.equal(f.sent[0].lines.length, 1);
  assert.equal(f.files.size, 0);
  const again = fake({ whisper: answer("one two") });
  await runAnalyze(again.io, { url: "https://x/a.mp3", ear: "models" });
  assert.equal(again.sent[0].models, true);
});

test("earLines splits at pauses and long runs", () => {
  const w = (text: string, start: number, end: number) => ({ text, start, end });
  const two = earLines([w("a", 0, 0.4), w("b", 0.5, 0.9), w("c", 2.0, 2.6)]);
  assert.deepEqual(two.map((l) => [l.start, l.text]), [[0, "a b"], [2, "c"]]);
  const run = Array.from({ length: 60 }, (_, i) => w(`w${i}`, i * 0.5, i * 0.5 + 0.5));
  const parts = earLines(run);
  assert.ok(parts.length >= 3 && parts.every((l) => l.length <= 12.01));
  assert.equal(earLines([w("x", 0, 0.2)]).length, 0);
});

test("compare refuses the ear option", async () => {
  const f = fake({});
  await assert.rejects(runAnalyze(f.io, { url: "https://x/a.mp3", before: "https://x/b.mp3", ear: "basic" }), /ear/);
});

/** A runner that never makes a release, with a clock that moves when the flow sleeps. */
function silent(failure?: AnalyzeIO["failure"]) {
  const f = fake({});
  let t = 0;
  f.io.dispatch = async () => undefined;
  f.io.now = () => t;
  f.io.sleep = async (ms) => { t += ms; };
  f.io.failure = failure;
  return f;
}

test("a failed run is reported, not 'measuring' forever", async () => {
  const f = silent(async () => "run 7 ended failure.");
  await assert.rejects(runAnalyze(f.io, { url: "https://x/a.mp3" }), /Analysis run failed: run 7 ended failure/);
});

test("no failed run known: still reported as running", async () => {
  const f = silent(async () => null);
  const result = await runAnalyze(f.io, { url: "https://x/a.mp3" });
  assert.deepEqual(result, { status: "running", id: ID, step: "measuring" });
  const g = silent(undefined);
  assert.equal((await runAnalyze(g.io, { url: "https://x/a.mp3" })).status, "running");
});

test("bad input is refused", async () => {
  const f = fake({});
  await assert.rejects(runAnalyze(f.io, {}), /job_id or url/);
  await assert.rejects(runAnalyze(f.io, { url: "http://x" }), /https/);
  assert.notEqual(sibling(ID, 1), sibling(ID, 2));
});
