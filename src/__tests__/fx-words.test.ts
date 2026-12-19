// FX.words (scripts/fx-words.js): helpers over VOICE word times, pure reads, safe when a word or VOICE is missing.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const src = readFileSync(join(root, "scripts", "fx-words.js"), "utf8");

const VOICE = [
  { start: 0.4, end: 2.0, text: "You can never learn, never!", words: [
    { text: "You", start: 0.4, end: 0.6 }, { text: "can", start: 0.6, end: 0.8 }, { text: "never", start: 0.8, end: 1.2 },
    { text: "learn", start: 1.2, end: 1.6 }, { text: "never", start: 1.6, end: 2.0 } ] },
  { start: 2.5, end: 3.5, text: "Start today.", words: [{ text: "Start", start: 2.5, end: 3.0 }, { text: "today", start: 3.0, end: 3.5 }] },
  { start: 4, end: 5, text: "Mismatch of count here", words: [{ text: "mismatch", start: 4, end: 4.5 }, { text: "of", start: 4.5, end: 5 }] },
];
function load(voice: any): any {
  const win: any = { FX: {}, VOICE: voice };
  new Function("window", src)(win);
  return win.FX;
}

test("words: flat list over all lines or a range, written text with punctuation", () => {
  const FX = load(VOICE);
  const all = FX.words();
  assert.equal(all.length, 9);
  assert.equal(all[4].text, "never!");
  assert.equal(all[4].line, 0);
  assert.equal(all[4].n, 4);
  assert.deepEqual(FX.words(1, 1).map((w: any) => w.text), ["Start", "today."]);
  assert.equal(FX.words(1).length, 4);
  assert.equal(FX.words(5, 9).length, 0);
});

test("words: when the written count differs the spoken text is kept", () => {
  const FX = load(VOICE);
  assert.deepEqual(FX.words(2, 2).map((w: any) => w.text), ["mismatch", "of"]);
});

test("find / time: string ignores case and punctuation, nth picks the repeat, regexp works", () => {
  const FX = load(VOICE);
  assert.equal(FX.words.find("NEVER").start, 0.8);
  assert.equal(FX.words.find("never", { nth: 1 }).start, 1.6);
  assert.equal(FX.words.find("never", { nth: 2 }), null);
  assert.equal(FX.words.time("today"), 3.0);
  assert.equal(FX.words.find(/^to/).text, "today.");
  assert.equal(FX.words.find(/^to/g).text, "today.", "a global regexp gives the same answer twice");
  assert.equal(FX.words.time("nothere", { fallback: 7 }), 7);
  assert.equal(FX.words.time("nothere"), 0);
  assert.equal(FX.words.time("never", { from: 1 }), 0, "range excludes line 0");
});

test("at: null before the first word, then the last started word with speaking flag", () => {
  const FX = load(VOICE);
  assert.equal(FX.words.at(0.1), null);
  let r = FX.words.at(0.9);
  assert.equal(r.word.text, "never");
  assert.equal(r.speaking, true);
  r = FX.words.at(2.2);
  assert.equal(r.word.text, "never!");
  assert.equal(r.speaking, false);
  assert.equal(FX.words.at(9).word.text, "of");
});

test("no VOICE or broken lines: empty and null, never throws", () => {
  for (const v of [undefined, [], [{}], [{ text: "x" }], [null]]) {
    const FX = load(v);
    assert.equal(FX.words().length, 0);
    assert.equal(FX.words.find("x"), null);
    assert.equal(FX.words.at(1), null);
    assert.equal(FX.words.time("x", { fallback: 2 }), 2);
  }
});
