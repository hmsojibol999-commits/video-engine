// Task 13: the fusion timeline. The runner writes spans (sound, silence, sound tags, picture problems, clipping);
// here the heard words are joined into them, so one list shows what is spoken, played and seen at each time.
import type { HeardWord } from "./compare.js";

export interface Span {
  start: number;
  end: number;
  db: number | null;
  audio: "sound" | "silent" | null;
  sounds: string[];
  picture: string[];
  clipping: boolean;
}

const WORDS_PER_LINE = 10;

export function timelineText(spans: Span[], words: HeardWord[] | null, maxLines = 40): string {
  const lines = spans.slice(0, maxLines).map((s, i) => {
    const last = i === spans.length - 1;
    const part: string[] = [`${s.start.toFixed(1)}-${s.end.toFixed(1)} s`];
    if (s.db !== null) part.push(`${s.db} dB`);
    if (s.audio) part.push(s.audio);
    if (s.sounds.length) part.push(`tags ${s.sounds.join("+")}`);
    if (s.picture.length) part.push(`picture ${s.picture.join("+")}`);
    if (s.clipping) part.push("CLIPPING");
    if (words) {
      const inside = words.filter((w) => w.start >= s.start && (w.start < s.end || (last && w.start <= s.end)));
      if (inside.length) part.push(`"${inside.slice(0, WORDS_PER_LINE).map((w) => w.text).join(" ")}${inside.length > WORDS_PER_LINE ? " ..." : ""}" (${inside.length} words)`);
      else if (s.audio === "sound") part.push("no words heard");
    }
    return part.join(" | ");
  });
  const more = spans.length > maxLines ? `\n...(${spans.length - maxLines} more spans cut)` : "";
  return `TIMELINE (time | level | sound | tags | picture${words ? " | words" : ""}):\n${lines.join("\n")}${more}`;
}
