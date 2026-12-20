import assert from "node:assert/strict";
import test from "node:test";
import { compareToScript, crossCheck, editDistance, tokens } from "../compare.js";

const SCRIPT = "Good morning everyone. Today we will look at a simple habit. Small wins add up.";
const words = (list: string[]) => list.map((t, i) => ({ text: t, start: i * 0.5, end: i * 0.5 + 0.4 }));

test("tokens drop punctuation and case", () => {
  assert.deepEqual(tokens("Good, Morning! it's"), ["good", "morning", "it's"]);
});

test("editDistance", () => {
  assert.equal(editDistance("wins", "winds"), 1);
  assert.equal(editDistance("easiest", "hardest"), 3);
});

test("identical text has no differences", () => {
  const c = compareToScript(SCRIPT, words(SCRIPT.split(" ")));
  assert.equal(c.diffs.length, 0);
  assert.equal(c.matched, c.scriptWords);
});

test("missing word is found with a time", () => {
  const heard = SCRIPT.split(" ").filter((w) => w !== "simple");
  const c = compareToScript(SCRIPT, words(heard));
  assert.equal(c.diffs.length, 1);
  assert.equal(c.diffs[0].type, "missing");
  assert.equal(c.diffs[0].scriptWord, "simple");
  assert.ok(!c.diffs[0].unsure);
});

test("extra word is found", () => {
  const heard = SCRIPT.split(" ");
  heard.splice(6, 0, "really");
  const c = compareToScript(SCRIPT, words(heard));
  assert.deepEqual(c.diffs.map((d) => [d.type, d.heardWord]), [["extra", "really"]]);
});

test("a clearly different word is changed and sure", () => {
  const c = compareToScript("finish the easiest one", words(["finish", "the", "hardest", "one"]));
  assert.equal(c.diffs.length, 1);
  assert.equal(c.diffs[0].type, "changed");
  assert.equal(c.diffs[0].unsure, false);
});

test("one letter off is changed but unsure", () => {
  const c = compareToScript("small wins add up", words(["small", "winds", "add", "up"]));
  assert.equal(c.diffs[0].type, "changed");
  assert.equal(c.diffs[0].unsure, true);
});

test("cross check: second model agrees with a real fault", () => {
  const c = compareToScript("a simple habit", words(["a", "habit"]));
  const out = crossCheck(c.diffs, words(["a", "howall", "habit"]));
  assert.equal(out[0].unsure, false);
  assert.equal(out[0].second, "agrees");
});

test("cross check: second model heard the script word, so Whisper may be wrong", () => {
  const c = compareToScript("a simple habit", words(["a", "habit"]));
  const out = crossCheck(c.diffs, words(["a", "simple", "habit"]));
  assert.equal(out[0].unsure, true);
  assert.equal(out[0].second, "disagrees");
});

test("cross check: an extra word the second model did not hear is unsure", () => {
  const heard = ["a", "really", "habit"];
  const c = compareToScript("a habit", words(heard));
  const out = crossCheck(c.diffs, words(["a", "habit"]));
  assert.equal(out[0].unsure, true);
});

test("low word confidence makes a changed word unsure", () => {
  const heard = [{ text: "a", start: 0, end: 0.2 }, { text: "hack", start: 0.3, end: 0.6, prob: 0.4 }, { text: "now", start: 0.7, end: 1 }];
  const c = compareToScript("a habit now", heard);
  assert.equal(c.diffs[0].unsure, true);
});
