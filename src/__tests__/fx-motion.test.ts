// FX.arrow / FX.callout / FX.timeline (scripts/fx-motion.js): pure functions of t, built once per id, sane start and end states.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const src = readFileSync(join(root, "scripts", "fx-motion.js"), "utf8");

function node(): any {
  const attrs: any = {};
  return {
    attrs, style: {} as any, children: [] as any[], textContent: "",
    setAttribute(k: string, v: any) { attrs[k] = String(v); },
    appendChild(c: any) { this.children.push(c); },
  };
}
function load(): any {
  const win: any = { FX: {} };
  const doc: any = { createElementNS: () => node(), createElement: () => node() };
  new Function("window", "document", src)(win, doc);
  return win.FX;
}
const snap = (c: any) => JSON.stringify(c, (k, v) => (k === "_fxm" ? undefined : v));

test("arrow: hidden before at, full line and head after, built once", () => {
  const FX = load(), c = node();
  const o = { from: [0, 0], to: [400, 0], at: 1, dur: 1 };
  assert.equal(FX.arrow(c, 0.5, o), 0);
  const line = c._fxm["arrow:a"].line, head = c._fxm["arrow:a"].head;
  assert.equal(line.style.opacity, 0);
  assert.equal(head.style.opacity, 0);
  assert.equal(FX.arrow(c, 3, o), 1);
  assert.equal(line.style.strokeDashoffset, "0");
  assert.equal(head.style.opacity, 1);
  assert.equal(c.children.length, 1, "one svg only");
  assert.ok(/^M0 0 Q200 0 400 0$/.test(line.attrs.d), line.attrs.d);
});

test("arrow: progress never goes down and bend moves the middle sideways", () => {
  const FX = load();
  let prev = -1;
  for (let t = 0; t <= 2; t += 0.05) {
    const k = FX.arrow(node(), t, { at: 0.2, dur: 1 });
    assert.ok(k >= prev - 1e-9);
    prev = k;
  }
  const c = node();
  FX.arrow(c, 5, { from: [0, 0], to: [400, 0], bend: 100 });
  assert.ok(/Q200 100 /.test(c._fxm["arrow:a"].line.attrs.d), c._fxm["arrow:a"].line.attrs.d);
});

test("callout: dot, then line, then label; ends full size", () => {
  const FX = load(), c = node();
  const o = { x: 100, y: 100, tx: 400, ty: 50, text: "Look", at: 1, dur: 1 };
  FX.callout(c, 0.5, o);
  const m = c._fxm["callout:c"];
  assert.equal(m.dot.attrs.r, "0");
  assert.equal(m.lab.style.opacity, 0);
  FX.callout(c, 3, o);
  assert.equal(m.line.attrs.x2, "400");
  assert.equal(m.line.attrs.y2, "50");
  assert.ok(m.lab.style.transform.includes("scale(1)"), m.lab.style.transform);
  assert.equal(m.lab.textContent, "Look");
  assert.equal(m.lab.style.opacity, 1);
});

test("timeline: nodes pop in order along the line", () => {
  const FX = load(), c = node();
  const o = { items: ["A", "B", "C"], x: 0, y: 0, len: 400, at: 0, dur: 2 };
  FX.timeline(c, 0.01, o);
  const m = c._fxm["timeline:t"];
  assert.ok(parseFloat(m.nodes[0].dot.attrs.r) >= 0);
  assert.equal(m.nodes[2].dot.attrs.r, "0");
  FX.timeline(c, 1.1, o); // just after half way: middle node has started, last not yet
  assert.ok(parseFloat(m.nodes[1].dot.attrs.r) > 0);
  assert.equal(m.nodes[2].dot.attrs.r, "0");
  assert.equal(FX.timeline(c, 5, o), 1);
  assert.ok(m.nodes.every((n: any) => parseFloat(n.dot.attrs.r) > 0));
  assert.equal(m.line.attrs.x2, "400");
  assert.equal(m.nodes[1].lab.style.top, "56px", "odd label below");
});

test("same t gives the same state in any call order (seek-pure)", () => {
  const FX = load();
  const run = (times: number[]) => {
    const c = node();
    for (const t of times) {
      FX.arrow(c, t, { at: 0.5, bend: 40 });
      FX.callout(c, t, { text: "x", at: 0.5 });
      FX.timeline(c, t, { at: 0.5 });
    }
    return snap(c);
  };
  assert.equal(run([1.7]), run([9, 0.1, 1.7]));
});
