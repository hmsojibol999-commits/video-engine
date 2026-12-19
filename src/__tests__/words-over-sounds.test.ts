import assert from "node:assert/strict";
import test from "node:test";
import { wordsOverSounds } from "../analyze-flow.js";

const w = (text: string, start: number, end: number) => ({ text, start, end });

test("word inside applause is reported as unsure", () => {
  const note = wordsOverSounds([w("Hello", 1, 1.5), w("Thank", 12, 12.4), w("you", 12.4, 12.8)], [{ tag: "applause", start: 7.2, end: 17.3 }]);
  assert.match(note ?? "", /UNSURE words: 2 of 3 heard at 12\.0-12\.8 s .* applause/);
});

test("noise, speech-only or no sounds give no note", () => {
  const words = [w("Hello", 1, 1.5)];
  assert.equal(wordsOverSounds(words, [{ tag: "noise", start: 0, end: 5 }]), null);
  assert.equal(wordsOverSounds(words, []), null);
  assert.equal(wordsOverSounds(words, [{ tag: "music", start: 3, end: 5 }]), null);
});
