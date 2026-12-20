// FX.type (scripts/fx-type.js): gradient, outline, track and sheen text styles are pure functions of t, with sane start and end values.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const src = readFileSync(join(root, "scripts", "fx-type.js"), "utf8");

function load(): any {
  const win: any = { FX: {} };
  new Function("window", src)(win);
  return win.FX;
}
const el = () => ({ style: {} as any });
const snap = (e: any) => JSON.stringify(e.style);

test("FX.type exists and unknown style does nothing", () => {
  const FX = load();
  assert.equal(typeof FX.type, "function");
  const e = el();
  assert.equal(FX.type(e, 1, { style: "nope" }), 0);
  assert.equal(snap(e), "{}");
});

test("gradient: hidden before at, visible after, loops without a seam", () => {
  const { type } = load();
  const a = el();
  type(a, 0.5, { style: "gradient", at: 1 });
  assert.equal(a.style.opacity, 0);
  type(a, 3, { style: "gradient", at: 1, speed: 0.5 });
  assert.equal(a.style.opacity, 1);
  assert.ok(a.style.backgroundImage.startsWith("linear-gradient(90deg,"));
  assert.equal(a.style.webkitTextFillColor, "transparent");
  const p1 = el(), p2 = el();
  type(p1, 3, { style: "gradient", speed: 0.5 });
  type(p2, 5, { style: "gradient", speed: 0.5 }); // 2 s later = one full colour cycle at 0.5/s
  assert.equal(p1.style.backgroundPosition, p2.style.backgroundPosition);
  const first = a.style.backgroundImage.match(/#[0-9a-f]{6}/gi);
  assert.equal(first[0], first[first.length - 1], "first colour repeats at the end");
});

test("outline: stroke first, fill later", () => {
  const { type } = load();
  const e = el();
  type(e, 0.1, { style: "outline", at: 0, dur: 1, stroke: 5, color: "#0ff", fill: "#fff" });
  assert.equal(e.style.webkitTextStroke, "5px #0ff");
  assert.equal(e.style.webkitTextFillColor, "transparent");
  type(e, 2, { style: "outline", at: 0, dur: 1, stroke: 5, color: "#0ff", fill: "#fff" });
  assert.ok(/color-mix\(in srgb, #fff 100%/.test(e.style.webkitTextFillColor), e.style.webkitTextFillColor);
  assert.equal(e.style.opacity, 1);
});

test("track: spacing closes from wide to the end value, never grows", () => {
  const { type } = load();
  let prev = Infinity;
  for (let t = 0; t <= 1.5; t += 0.05) {
    const e = el();
    type(e, t, { style: "track", at: 0, dur: 1, from: 0.6, to: 0.04 });
    const v = parseFloat(e.style.letterSpacing);
    assert.ok(v <= prev + 1e-9, `grew at ${t}`);
    assert.ok(v >= 0.04 - 1e-9 && v <= 0.6 + 1e-9);
    prev = v;
  }
  assert.ok(Math.abs(prev - 0.04) < 1e-9);
});

test("sheen: no band before at, band moves, loops by period", () => {
  const { type } = load();
  const b = el();
  type(b, 0.2, { style: "sheen", at: 1 });
  assert.ok(!b.style.backgroundImage.includes("rgba"), "plain before at");
  const x = el(), y = el(), z = el();
  type(x, 1.5, { style: "sheen", at: 1, period: 2 });
  type(y, 2.0, { style: "sheen", at: 1, period: 2 });
  type(z, 3.5, { style: "sheen", at: 1, period: 2 });
  assert.notEqual(x.style.backgroundImage, y.style.backgroundImage);
  const w = el();
  type(w, 1.5 + 2, { style: "sheen", at: 1, period: 2 });
  assert.equal(w.style.backgroundImage, x.style.backgroundImage, "one period later is the same");
  void z;
});

test("same t gives the same style in any call order (seek-pure)", () => {
  const { type } = load();
  for (const style of ["gradient", "outline", "track", "sheen"]) {
    const a = el();
    type(a, 2.3, { style, at: 0.5 });
    const ref = snap(a);
    const b = el();
    type(b, 9, { style, at: 0.5 }); type(b, 0.1, { style, at: 0.5 });
    type(b, 2.3, { style, at: 0.5 });
    assert.equal(snap(b), ref, style);
  }
});
