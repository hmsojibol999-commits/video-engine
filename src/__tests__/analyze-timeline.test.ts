import assert from "node:assert/strict";
import test from "node:test";
import { timelineText, type Span } from "../analyze-timeline.js";

const span = (o: Partial<Span>): Span => ({ start: 0, end: 1, db: -20, audio: "sound", sounds: [], picture: [], clipping: false, ...o });
const w = (text: string, start: number) => ({ text, start, end: start + 0.3 });

test("words are joined into the span they start in", () => {
  const text = timelineText([span({ start: 0, end: 2 }), span({ start: 2, end: 4, audio: "silent", db: -60 })], [w("hello", 0.2), w("there", 1.1), w("late", 2.5)] as never);
  assert.match(text, /0\.0-2\.0 s \| -20 dB \| sound \| "hello there" \(2 words\)/);
  assert.match(text, /2\.0-4\.0 s \| -60 dB \| silent \| "late" \(1 words\)/);
});

test("sound without words says so, only when words are known", () => {
  const spans = [span({ sounds: ["music"] })];
  assert.match(timelineText(spans, [] as never), /tags music \| no words heard/);
  assert.doesNotMatch(timelineText(spans, null), /no words heard/);
});

test("problems are shown and long lists are cut", () => {
  const text = timelineText([span({ picture: ["black"], clipping: true }), span({ start: 1, end: 2 }), span({ start: 2, end: 3 })], null, 2);
  assert.match(text, /picture black \| CLIPPING/);
  assert.match(text, /1 more spans cut/);
});
