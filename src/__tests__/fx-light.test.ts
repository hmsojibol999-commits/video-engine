// FX.sparkle / FX.flash (scripts/fx-light.js): pure functions of t, deterministic, sane start and end states.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const src = readFileSync(join(root, "scripts", "fx-light.js"), "utf8");

function canvas(): any {
  const log: any[] = [];
  const g: any = {
    log, globalCompositeOperation: "source-over", fillStyle: "",
    clearRect: () => log.push(["clear"]),
    fillRect: (...a: any[]) => log.push(["rect", g.fillStyle, ...a]),
    beginPath: () => {}, closePath: () => {},
    moveTo: (x: number, y: number) => log.push(["m", x, y]),
    quadraticCurveTo: () => {}, fill: () => log.push(["fill", g.fillStyle]),
    createRadialGradient: () => ({ addColorStop: () => {} }),
  };
  return { width: 1000, height: 2000, getContext: () => g, g };
}
function load(): any {
  const win: any = { FX: {} };
  new Function("window", src)(win);
  return win.FX;
}
const drawn = (c: any) => c.g.log.filter((e: any[]) => e[0] === "fill" || e[0] === "rect").length;

test("flash: nothing before at or after dur, strongest right at start, fades", () => {
  const FX = load();
  let c = canvas();
  assert.equal(FX.flash(c, 0.5, { at: 1, dur: 0.4 }), 0);
  assert.equal(drawn(c), 0);
  c = canvas();
  const a = FX.flash(c, 1.0, { at: 1, dur: 0.4, peak: 0.8 });
  assert.ok(Math.abs(a - 0.8) < 1e-9);
  assert.equal(drawn(c), 1);
  const b = FX.flash(canvas(), 1.2, { at: 1, dur: 0.4, peak: 0.8 });
  assert.ok(b > 0 && b < a);
  assert.equal(FX.flash(canvas(), 1.4, { at: 1, dur: 0.4 }), 0);
});

test("sparkle: hidden outside [at,end), stars stay inside the box", () => {
  const FX = load();
  let c = canvas();
  assert.equal(FX.sparkle(c, 0.5, { at: 1 }), 0);
  assert.equal(drawn(c), 0);
  c = canvas();
  const k = FX.sparkle(c, 3, { at: 1, count: 40, x: 100, y: 200, w: 300, h: 400, size: 20 });
  assert.equal(k, 1);
  assert.ok(drawn(c) > 0, "some stars twinkle at t=3");
  for (const e of c.g.log) {
    if (e[0] === "m") {
      assert.ok(e[1] >= 100 - 20 && e[1] <= 400 + 20, "x " + e[1]);
      assert.ok(e[2] >= 200 - 20 && e[2] <= 600 + 20 + 20, "y " + e[2]);
    }
  }
  assert.equal(FX.sparkle(canvas(), 9, { at: 1, end: 5 }), 0);
});

test("same t gives the same drawing in any call order (seek-pure, seeded)", () => {
  const FX = load();
  const run = (times: number[]) => {
    const c = canvas();
    for (const t of times) FX.sparkle(c, t, { at: 0.5, seed: 3 });
    const log = c.g.log, i = log.map((e: any[]) => e[0]).lastIndexOf("clear");
    return JSON.stringify(log.slice(i));
  };
  assert.equal(run([2.2]), run([9, 0.1, 2.2]));
  assert.ok(run([2.2]).includes('"fill"'));
});
