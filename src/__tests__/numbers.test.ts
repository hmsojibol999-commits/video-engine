import assert from "node:assert/strict";
import test from "node:test";
import { speed } from "../analyze-flow.js";
import { compareToScript, tokens } from "../compare.js";

const heard = (text: string) => text.split(" ").map((w, i) => ({ text: w, start: i, end: i + 0.5 }));

test("a hyphenated word and a digit match the written words", () => {
  const result = compareToScript("after the ten-hour flight, twenty-five times", heard("after the 10 -hour flight 25 times"));
  assert.deepEqual(result.diffs, []);
});

test("speed counts words per minute, with and without long pauses", () => {
  const words = [0, 0.5, 1, 1.5, 4].map((t) => ({ text: "w", start: t, end: t + 0.5 }));
  assert.equal(speed(words), "speed: 67 words/min, 120 without long pauses");
});

test("decimals and long numbers are left alone", () => {
  assert.deepEqual(tokens("3.5 and 1000"), ["35", "and", "1000"]);
});
