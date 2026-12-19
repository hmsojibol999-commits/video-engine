// FX.pixel (scripts/fx-pixel.js, from pixelfx MIT): same t must give the same pixels, whatever was drawn before.
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const src = readFileSync(join(root, "scripts", "fx-pixel.js"), "utf8");

function load() {
  let last = "";
  const small = () => ({
    width: 0, height: 0,
    getContext: () => ({
      createImageData: (w: number, h: number) => ({ data: new Uint8ClampedArray(w * h * 4) }),
      putImageData: (img: any) => { last = createHash("sha1").update(img.data).digest("hex") + ":" + img.data.some((v: number) => v > 0); },
    }),
  });
  const win: any = {};
  new Function("window", "document", src)(win, { createElement: small });
  const canvas: any = { width: 1080, height: 1920, getContext: () => ({ clearRect() {}, drawImage() {} }) };
  return { draw: (t: number, o: any) => { last = ""; const on = win.FX.pixel(canvas, t, o); return { on, hash: last }; } };
}

for (const name of ["confetti", "pow", "poof"]) {
  test(`pixel ${name}: seek-pure, draws, ends`, () => {
    const a = load(), o = { name, at: 1 };
    const first = a.draw(1.5, o);
    assert.equal(first.on, true);
    assert.match(first.hash, /:true$/);
    a.draw(1.9, o);
    a.draw(1.1, o);
    assert.equal(a.draw(1.5, o).hash, first.hash);
    assert.equal(load().draw(1.5, o).hash, first.hash);
    assert.equal(a.draw(0.9, o).on, false);
    assert.equal(a.draw(9, o).on, false);
  });
}
