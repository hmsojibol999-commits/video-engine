// FX.timewarp (scripts/fx-time.js): slow-mo / hold as a pure function of t, no jumps, lag and recover as written.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const src = readFileSync(join(root, "scripts", "fx-time.js"), "utf8");

function load(): any {
  const win: any = { FX: {} };
  new Function("window", src)(win);
  return win.FX;
}
const near = (a: number, b: number, m = "") => assert.ok(Math.abs(a - b) < 1e-9, `${m} ${a} vs ${b}`);

test("timewarp exists with .rate", () => {
  const FX = load();
  assert.equal(typeof FX.timewarp, "function");
  assert.equal(typeof FX.timewarp.rate, "function");
});

test("no segments: scene time equals t", () => {
  const { timewarp } = load();
  for (const t of [0, 0.4, 3, 99]) near(timewarp(t, []), t);
  near(timewarp(2, null), 2);
});

test("slow-mo: normal before, slow inside, lag after", () => {
  const { timewarp } = load();
  const seg = { at: 2, dur: 2, rate: 0.25 };
  near(timewarp(1.5, seg), 1.5, "before");
  near(timewarp(2, seg), 2, "start");
  near(timewarp(3, seg), 2.25, "inside");
  near(timewarp(4, seg), 2.5, "end");
  near(timewarp(6, seg), 4.5, "after lags by 1.5");
});

test("hold: rate 0 freezes the scene", () => {
  const { timewarp } = load();
  const seg = { at: 3, dur: 1.5, rate: 0 };
  near(timewarp(3, seg), 3);
  near(timewarp(4, seg), 3);
  near(timewarp(4.5, seg), 3);
  near(timewarp(5.5, seg), 4);
});

test("recover: scene catches up with real time", () => {
  const { timewarp } = load();
  const seg = { at: 2, dur: 2, rate: 0.25, recover: 3 };
  near(timewarp(7, seg), 7, "caught up at at+dur+recover");
  near(timewarp(9, seg), 9, "stays caught up");
  const mid = timewarp(5.5, seg);
  assert.ok(mid > 3.5 && mid < 5.5, `mid ${mid}`);
});

test("monotonic and continuous, never goes backwards", () => {
  const { timewarp } = load();
  const segs = [{ at: 1, dur: 1, rate: 0 }, { at: 4, dur: 2, rate: 0.3, recover: 2 }, { at: 5, dur: 3, rate: 0.5 }];
  let prev = timewarp(0, segs);
  for (let t = 0.01; t < 14; t += 0.01) {
    const s = timewarp(t, segs);
    assert.ok(s >= prev - 1e-9, `back at ${t}`);
    assert.ok(s - prev < 0.02 * 2 + 1e-6, `jump at ${t}: ${s - prev}`);
    prev = s;
  }
});

test("same t gives the same value in any call order (seek-pure)", () => {
  const { timewarp } = load();
  const segs = [{ at: 1, dur: 1.5, rate: 0.2, recover: 1 }];
  const a = timewarp(5, segs);
  timewarp(1.2, segs); timewarp(9, segs);
  near(timewarp(5, segs), a);
});

test("rate() reports the speed", () => {
  const { timewarp } = load();
  const seg = { at: 2, dur: 2, rate: 0.25, recover: 2 };
  assert.equal(timewarp.rate(1, seg), 1);
  assert.equal(timewarp.rate(3, seg), 0.25);
  assert.ok(timewarp.rate(5, seg) > 1);
  assert.equal(timewarp.rate(9, seg), 1);
});

test("toolbox.js has the five new grade looks", () => {
  const tb = readFileSync(join(root, "scripts", "toolbox.js"), "utf8");
  for (const look of ["faded", "sad", "tense", "happy", "romantic"]) assert.ok(new RegExp(`\\b${look}: \\[\\[`).test(tb), look);
});
