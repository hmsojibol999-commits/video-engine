// FX.flow / FX.compare (scripts/fx-diagram.js): pure functions of t, built once per id, sane start and end states.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const src = readFileSync(join(root, "scripts", "fx-diagram.js"), "utf8");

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
const snap = (c: any) => JSON.stringify(c, (k, v) => (k === "_fxd" ? undefined : v));

test("flow: boxes pop in order, arrows draw after, ends full", () => {
  const FX = load(), c = node();
  const o = { steps: ["A", "B", "C"], x: 0, y: 0, w: 200, h: 100, gap: 100, at: 0, per: 1 };
  FX.flow(c, 0.01, o);
  const m = c._fxd["flow:f"];
  assert.equal(m.boxes.length, 3);
  assert.equal(m.links.length, 2);
  assert.ok(m.boxes[2].style.transform.includes("scale(0)"), m.boxes[2].style.transform);
  assert.equal(m.links[0].line.style.opacity, 0);
  assert.equal(FX.flow(c, 9, o), 1);
  assert.ok(m.boxes.every((b: any) => b.style.transform.includes("scale(1)")));
  assert.equal(m.links[0].line.attrs.x2, "288", "first arrow ends before box 2 (x=300 minus 12)");
  assert.equal(m.links[1].head.style.opacity, 1);
  assert.equal(m.boxes[1].textContent, "B");
});

test("flow: vertical stacks boxes down", () => {
  const FX = load(), c = node();
  FX.flow(c, 9, { steps: ["A", "B"], x: 50, y: 10, w: 200, h: 100, gap: 80, dir: "v" });
  const m = c._fxd["flow:f"];
  assert.equal(m.boxes[0].style.left, "50px");
  assert.equal(m.boxes[1].style.left, "50px");
  assert.equal(m.boxes[1].style.top, "190px");
});

test("compare: titles first, rows slide in, ends in place", () => {
  const FX = load(), c = node();
  const o = { left: { title: "Old", items: ["a", "b"] }, right: { title: "New", items: ["c", "d"] }, x: 0, y: 0, w: 400, gap: 60, at: 1, per: 0.5 };
  FX.compare(c, 0.5, o);
  const m = c._fxd["compare:v"];
  assert.equal(m.a.items[0].style.opacity, 0);
  assert.ok(m.a.title.style.transform.includes("scale(0)"));
  assert.equal(FX.compare(c, 9, o), 1);
  assert.equal(m.a.items[1].style.opacity, 1);
  assert.equal(m.b.items[0].style.transform, "translateX(0px)");
  assert.equal(m.b.items[0].style.left, "460px");
  assert.equal(m.a.title.textContent, "Old");
  assert.equal(m.vs.textContent, "VS");
});

test("progress never goes down", () => {
  const FX = load();
  let pf = -1, pc = -1;
  for (let t = 0; t <= 5; t += 0.05) {
    const a = FX.flow(node(), t, { at: 0.2 }), b = FX.compare(node(), t, { left: { items: ["x"] }, right: { items: ["y"] }, at: 0.2 });
    assert.ok(a >= pf - 1e-9 && b >= pc - 1e-9);
    pf = a; pc = b;
  }
});

test("same t gives the same state in any call order (seek-pure)", () => {
  const FX = load();
  const run = (times: number[]) => {
    const c = node();
    for (const t of times) {
      FX.flow(c, t, { at: 0.5 });
      FX.compare(c, t, { left: { title: "A", items: ["x"] }, right: { title: "B", items: ["y"] }, at: 0.5 });
    }
    return snap(c);
  };
  assert.equal(run([1.7]), run([9, 0.1, 1.7]));
});
