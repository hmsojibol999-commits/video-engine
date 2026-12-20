import assert from "node:assert/strict";
import test from "node:test";
import { LEVEL_FILTER } from "../media.js";

test("final level filter matches the render_html target", () => {
  assert.match(LEVEL_FILTER, /loudnorm=I=-16:TP=-1\.5/);
  assert.match(LEVEL_FILTER, /aresample=48000$/);
});
