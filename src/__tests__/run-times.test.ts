import assert from "node:assert/strict";
import test from "node:test";
import { fmtDur, runTimes } from "../run-times.js";

const job = {
  name: "render",
  started_at: "2026-12-16T10:00:05Z",
  completed_at: "2026-12-16T10:08:35Z",
  steps: [
    { name: "Set up job", started_at: "2026-12-16T10:00:05Z", completed_at: "2026-12-16T10:00:07Z" },
    { name: "Render video", started_at: "2026-12-16T10:00:07Z", completed_at: "2026-12-16T10:07:19Z" },
    { name: "Upload", started_at: "2026-12-16T10:07:19Z", completed_at: "2026-12-16T10:08:30Z" },
  ],
};

test("fmtDur", () => {
  assert.equal(fmtDur(7), "7s");
  assert.equal(fmtDur(65), "1m 05s");
  assert.equal(fmtDur(-1), "?");
  assert.equal(fmtDur(NaN), "?");
});

test("completed run: start, end, total and slow steps only", () => {
  const s = runTimes({ status: "completed", created_at: "2026-12-16T10:00:00Z", run_started_at: "2026-12-16T10:00:02Z" }, [job]);
  const lines = s.split("\n");
  assert.equal(lines[0], "time: start 10:00:02Z end 10:08:35Z total 8m 33s");
  assert.equal(lines[1], "## render 8m 30s");
  assert.ok(s.includes("7m 12s: Render video"));
  assert.ok(s.includes("1m 11s: Upload"));
  assert.ok(!s.includes("Set up job"), "2 s step is hidden");
});

test("running run: elapsed from now, open step counted to now", () => {
  const now = Date.parse("2026-12-16T10:03:00Z");
  const running = { name: "render", started_at: "2026-12-16T10:00:05Z", steps: [{ name: "Render video", started_at: "2026-12-16T10:00:07Z" }] };
  const s = runTimes({ status: "in_progress", created_at: "2026-12-16T10:00:00Z" }, [running], now);
  assert.ok(s.startsWith("time: start 10:00:00Z running 3m 00s"));
  assert.ok(s.includes("2m 53s: Render video"));
});

test("no jobs, missing or bad times: no crash", () => {
  assert.equal(runTimes({ status: "completed", created_at: "bad" }, []), "");
  const s = runTimes({ status: "completed", created_at: "2026-12-16T10:00:00Z", updated_at: "2026-12-16T10:01:00Z" }, []);
  assert.equal(s, "time: start 10:00:00Z end 10:01:00Z total 1m 00s");
});

test("max 12 steps, the longest, in run order", () => {
  const steps = Array.from({ length: 15 }, (_, i) => ({
    name: `s${i}`,
    started_at: `2026-12-16T10:${String(i).padStart(2, "0")}:00Z`,
    completed_at: `2026-12-16T10:${String(i).padStart(2, "0")}:${String(10 + i).padStart(2, "0")}Z`,
  }));
  const s = runTimes({ status: "completed", created_at: "2026-12-16T10:00:00Z" }, [{ name: "j", started_at: "2026-12-16T10:00:00Z", completed_at: "2026-12-16T10:20:00Z", steps }]);
  const names = s.split("\n").filter((l) => l.startsWith("  ")).map((l) => l.split(": ")[1]);
  assert.equal(names.length, 12);
  assert.deepEqual(names, [...names].sort((a, b) => Number(a.slice(1)) - Number(b.slice(1))));
  assert.ok(!names.includes("s0") && names.includes("s14"));
});
