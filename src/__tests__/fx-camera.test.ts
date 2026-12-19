// FX.cam (scripts/fx-camera.js): pure function of t, holds and returns as written, no jumps, handheld stays small, depth layers move differently.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const src = readFileSync(join(root, "scripts", "fx-camera.js"), "utf8");

function load(): any {
  const FX: any = {};
  new Function("FX", src)(FX);
  return FX;
}
const fakeEl = (w = 1080, h = 1920): any => ({ offsetWidth: w, offsetHeight: h, style: {} as Record<string, string> });
const scaleOf = (el: any): number => Number(/scale\(([-0-9.]+)\)/.exec(el.style.transform)![1]);

test("FX.cam and FX.cam.state exist", () => {
  const FX = load();
  assert.equal(typeof FX.cam, "function");
  assert.equal(typeof FX.cam.state, "function");
});

test("same t gives the same state (seek-pure)", () => {
  const { cam } = load();
  const o = { hand: 0.7, breathe: 0.01, moments: [{ at: 1, dur: 2, to: 1.3, x: 40, y: 30 }], pan: { at: 0.5, dur: 3, dx: -80 } };
  for (const t of [0, 0.7, 1.9, 3.3, 12.5]) assert.deepEqual(cam.state(t, o), cam.state(t, o));
  // order of calls does not matter
  const a = cam.state(5, o); cam.state(1, o); cam.state(9, o);
  assert.deepEqual(cam.state(5, o), a);
});

test("push-in: nothing before, full zoom after, hold keeps it", () => {
  const { cam } = load();
  const o = { moments: [{ at: 2, dur: 2, to: 1.3, x: 30, y: 20 }] };
  assert.equal(cam.state(0, o).s, 1);
  assert.equal(cam.state(2, o).s, 1);
  const mid = cam.state(3, o).s;
  assert.ok(mid > 1.1 && mid < 1.2, `mid ${mid}`);
  const end = cam.state(4, o), later = cam.state(30, o);
  assert.ok(Math.abs(end.s - 1.3) < 1e-9 && Math.abs(later.s - 1.3) < 1e-9);
  assert.ok(Math.abs(later.x - 30) < 1e-9 && Math.abs(later.y - 20) < 1e-9);
});

test("hold:false comes back to normal after stay and back", () => {
  const { cam } = load();
  const o = { moments: [{ at: 1, dur: 1, to: 1.4, hold: false, stay: 0.5, back: 1 }] };
  assert.ok(Math.abs(cam.state(2.2, o).s - 1.4) < 1e-9, "stays at the peak");
  assert.ok(cam.state(3, o).s < 1.4 && cam.state(3, o).s > 1);
  assert.equal(cam.state(3.5, o).s, 1);
  assert.equal(cam.state(20, o).s, 1);
});

test("two moments: smooth path, no jumps in scale or focus", () => {
  const { cam } = load();
  const o = { moments: [{ at: 1, dur: 2, to: 1.3, x: 30, y: 30 }, { at: 3, dur: 2, to: 1.6, x: 70, y: 60 }, { at: 6, dur: 1.5, to: 1, x: 50, y: 50 }] };
  let prev = cam.state(0, o);
  for (let i = 1; i <= 60 * 9; i++) {
    const s = cam.state(i / 60, o);
    assert.ok(Math.abs(s.s - prev.s) < 0.02, `scale jump at ${i / 60}`);
    assert.ok(Math.abs(s.x - prev.x) < 1.5 && Math.abs(s.y - prev.y) < 1.5, `focus jump at ${i / 60}`);
    prev = s;
  }
  assert.ok(Math.abs(cam.state(9, o).s - 1) < 1e-9);
});

test("handheld stays small and moves smoothly", () => {
  const { cam } = load();
  const o = { hand: 1 };
  let prev = cam.state(0, o), moved = 0;
  for (let i = 1; i <= 60 * 40; i++) {
    const s = cam.state(i / 60, o);
    assert.ok(Math.abs(s.hx) <= 0.012 + 1e-9 && Math.abs(s.hy) <= 0.012 + 1e-9, "position limit");
    assert.ok(Math.abs(s.rot) <= 0.6 + 1e-9, "roll limit");
    assert.ok(Math.abs(s.hx - prev.hx) < 0.0015, `hx step at ${i / 60}`);
    moved = Math.max(moved, Math.abs(s.hx));
    prev = s;
  }
  assert.ok(moved > 0.003, "it really moves");
  assert.equal(cam.state(5, { hand: 0 }).hx, 0);
  // a different seed gives a different path
  assert.notEqual(cam.state(5, { hand: 1, seed: 3 }).hx, cam.state(5, { hand: 1, seed: 9 }).hx);
});

test("pan moves and holds", () => {
  const { cam } = load();
  const o = { pan: [{ at: 1, dur: 2, dx: -100 }, { at: 4, dur: 1, dy: 50 }] };
  assert.equal(cam.state(0, o).dx, 0);
  assert.ok(Math.abs(cam.state(3, o).dx + 100) < 1e-9);
  assert.ok(Math.abs(cam.state(10, o).dx + 100) < 1e-9 && Math.abs(cam.state(10, o).dy - 50) < 1e-9);
});

test("depth layers: near layer zooms and moves more than far layer", () => {
  const { cam } = load();
  const layers = [fakeEl(), fakeEl(), fakeEl()];
  cam(layers, 5, { moments: [{ at: 0, dur: 1, to: 1.4, x: 50, y: 50 }], pan: { at: 0, dur: 1, dx: -200 } });
  const [far, mid, near] = layers.map(scaleOf);
  assert.ok(far < mid && mid < near, `scales ${far} ${mid} ${near}`);
  const tx = layers.map((l) => Number(/translate\(([-0-9.]+)px/.exec(l.style.transform)![1]));
  assert.ok(Math.abs(tx[0]) < Math.abs(tx[2]), "near layer pans more");
  // one element: full strength
  const one = fakeEl();
  cam(one, 5, { moments: [{ at: 0, dur: 1, to: 1.4 }] });
  assert.ok(Math.abs(scaleOf(one) - 1.4) < 1e-3);
});

test("push toward a corner keeps that point still", () => {
  const { cam } = load();
  const el = fakeEl(1000, 2000);
  cam(el, 5, { moments: [{ at: 0, dur: 1, to: 2, x: 20, y: 30 }] });
  const m = /translate\(([-0-9.]+)px,([-0-9.]+)px\)/.exec(el.style.transform)!;
  // focus relative to centre: (-300, -400); translate = F*(1-s) = (300, 400)
  assert.ok(Math.abs(Number(m[1]) - 300) < 0.1 && Math.abs(Number(m[2]) - 400) < 0.1, el.style.transform);
});

test("bad input does not crash", () => {
  const { cam } = load();
  assert.doesNotThrow(() => cam(null, 1, {}));
  assert.doesNotThrow(() => cam(fakeEl(), NaN, { moments: [{}, { at: "x" }], pan: {}, hand: "a" }));
});
