// FX.cut (scripts/fx-cut.js): simple page transitions, pure functions of t, sane start and end states.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const src = readFileSync(join(root, "scripts", "fx-cut.js"), "utf8");

const el = (): any => ({ style: {} as any });
function load(): any {
  const win: any = { FX: {}, innerWidth: 1000, innerHeight: 2000 };
  new Function("window", src)(win);
  return win.FX;
}
const KINDS = ["circle", "push", "zoom", "flash", "glitch"];
const snap = (a: any, b: any) => JSON.stringify([a.style, b.style]);

test("every kind: only a before at, only b after at+dur", () => {
  const FX = load();
  for (const kind of KINDS) {
    const a = el(), b = el();
    assert.equal(FX.cut(a, b, 0.5, { kind, at: 1, dur: 1 }), 0, kind);
    assert.equal(a.style.visibility, "visible", kind);
    assert.equal(b.style.visibility, "hidden", kind);
    assert.equal(FX.cut(a, b, 3, { kind, at: 1, dur: 1 }), 1, kind);
    assert.equal(b.style.visibility, "visible", kind);
    assert.equal(a.style.visibility, "hidden", kind);
    assert.equal(b.style.transform, "", kind + " leaves b clean");
    assert.equal(b.style.filter, "", kind + " leaves b clean");
    assert.equal(b.style.clipPath, "", kind + " leaves b clean");
  }
});

test("circle: radius grows from 0 to the corner distance", () => {
  const FX = load();
  const r = (t: number) => { const a = el(), b = el(); FX.cut(a, b, t, { kind: "circle", at: 0, dur: 1, x: 100, y: 200 }); return b.style.clipPath; };
  assert.ok(/^circle\(\d+px at 100px 200px\)$/.test(r(0.5)), r(0.5));
  const n = (t: number) => parseInt(/circle\((\d+)px/.exec(r(t))![1], 10);
  assert.ok(n(0.2) < n(0.5) && n(0.5) < n(0.8));
  assert.equal(n(0.5), Math.round(Math.hypot(1000, 2000) / 2));
});

test("push: a leaves and b arrives, both full at the middle offsets", () => {
  const FX = load();
  let a = el(), b = el();
  FX.cut(a, b, 0.5, { kind: "push", at: 0, dur: 1 });
  assert.equal(a.style.transform, "translateX(-50%)");
  assert.equal(b.style.transform, "translateX(50%)");
  a = el(); b = el();
  FX.cut(a, b, 0.5, { kind: "push", at: 0, dur: 1, dir: "down" });
  assert.equal(a.style.transform, "translateY(50%)");
  assert.equal(b.style.transform, "translateY(-50%)");
});

test("flash: brightest at the swap, a before and b after", () => {
  const FX = load();
  const a = el(), b = el();
  FX.cut(a, b, 0.49, { kind: "flash", at: 0, dur: 1 });
  assert.equal(b.style.visibility, "hidden");
  const bright = parseFloat(/brightness\(([\d.]+)\)/.exec(a.style.filter)![1]);
  assert.ok(bright > 5.5, String(bright));
  const a2 = el(), b2 = el();
  FX.cut(a2, b2, 0.51, { kind: "flash", at: 0, dur: 1 });
  assert.equal(a2.style.visibility, "hidden");
  assert.ok(parseFloat(/brightness\(([\d.]+)\)/.exec(b2.style.filter)![1]) > 5.5);
});

test("glitch swaps at the middle", () => {
  const FX = load();
  const a = el(), b = el();
  FX.cut(a, b, 0.3, { kind: "glitch", at: 0, dur: 1 });
  assert.equal(b.style.visibility, "hidden");
  assert.ok(a.style.transform.includes("translateX"));
  FX.cut(a, b, 0.7, { kind: "glitch", at: 0, dur: 1 });
  assert.equal(a.style.visibility, "hidden");
  assert.equal(b.style.visibility, "visible");
});

test("same t gives the same state in any call order (seek-pure)", () => {
  const FX = load();
  for (const kind of KINDS) {
    const run = (times: number[]) => {
      const a = el(), b = el();
      for (const t of times) FX.cut(a, b, t, { kind, at: 0.5, dur: 1 });
      return snap(a, b);
    };
    assert.equal(run([1.1]), run([9, 0.1, 1.1]), kind);
  }
});
