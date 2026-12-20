// FX.text3d (scripts/fx-text3d.js): layered 3D text, pure function of t, sane start and end states.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const src = readFileSync(join(root, "scripts", "fx-text3d.js"), "utf8");

const mk = (): any => {
  const e: any = { style: {}, children: [], textContent: "" };
  e.appendChild = (c: any) => { e.children.push(c); return c; };
  return e;
};
function load(): any {
  const win: any = { FX: {} };
  const doc = { createElement: () => mk() };
  new Function("window", "document", src)(win, doc);
  return win.FX;
}

test("state: hidden before at, settled at the end of the turn", () => {
  const FX = load();
  const s0 = FX.text3d.state(0, { at: 1, dur: 1 });
  assert.equal(s0.k, 0);
  assert.equal(s0.opacity, 0);
  assert.equal(s0.rotY, -80);
  const s1 = FX.text3d.state(2, { at: 1, dur: 1 });
  assert.equal(s1.k, 1);
  assert.equal(s1.opacity, 1);
  assert.equal(s1.rotY, 0);
  assert.equal(s1.scale, 1);
});

test("state: no jump when the sway starts, then it moves within +-sway", () => {
  const FX = load();
  const o = { at: 0, dur: 1, sway: 10, period: 4 };
  assert.ok(Math.abs(FX.text3d.state(1.001, o).rotY) < 0.1);
  let max = 0;
  for (let t = 1; t < 12; t += 0.05) max = Math.max(max, Math.abs(FX.text3d.state(t, o).rotY));
  assert.ok(max <= 10.0001 && max > 8, String(max));
});

test("build: layers, depth range, front colour, edge colour", () => {
  const FX = load();
  const host = mk();
  FX.text3d(host, 5, { text: "HI", layers: 10, depth: 40, color: "#ffffff", size: 100 });
  const inner = host.children[0];
  assert.equal(inner.children.length, 10);
  assert.equal(inner.children[0].style.transform, "translateZ(-20.00px)");
  assert.equal(inner.children[9].style.transform, "translateZ(20.00px)");
  assert.equal(inner.children[9].style.color, "#ffffff");
  assert.equal(inner.children[0].style.color, "#737373");
  assert.equal(inner.children[0].textContent, "HI");
  assert.equal(host.style.perspective, "1400px");
});

test("non-hex colour gets a safe edge colour; layers are clamped", () => {
  const FX = load();
  const host = mk();
  FX.text3d(host, 5, { text: "A", layers: 500, color: "red" });
  assert.equal(host.children[0].children.length, 60);
  assert.equal(host.children[0].children[0].style.color, "#333");
  const h2 = mk();
  FX.text3d(h2, 5, { text: "A", layers: 0 });
  assert.equal(h2.children[0].children.length, 2);
});

test("same options build once; text change rebuilds", () => {
  const FX = load();
  const host = mk();
  FX.text3d(host, 1, { text: "A" });
  const first = host._t3d.inner;
  FX.text3d(host, 2, { text: "A" });
  assert.equal(host._t3d.inner, first);
  FX.text3d(host, 2, { text: "B" });
  assert.notEqual(host._t3d.inner, first);
});

test("same t gives the same transform in any call order (seek-pure)", () => {
  const FX = load();
  const run = (times: number[]) => {
    const host = mk();
    for (const t of times) FX.text3d(host, t, { text: "X", at: 0.5, dur: 1 });
    return host._t3d.inner.style.transform + host.style.opacity;
  };
  assert.equal(run([1.1]), run([9, 0.1, 1.1]));
});
