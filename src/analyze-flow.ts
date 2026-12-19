// The analyze_media steps (task 7b). No Cloudflare or GitHub code here: the Worker passes in an `AnalyzeIO`,
// so the whole flow can be tested with a fake. One call never blocks too long: it returns "running" and the
// caller calls again with the same arguments plus the id. Work already done is stored in the temp release.
import { compareToScript, crossCheck, type Diff, type HeardWord } from "./compare.js";
import { timelineText, type Span } from "./analyze-timeline.js";
import { parseWhisper, isQuotaError, type ChunkPlan, type TSegment } from "./transcript.js";

export interface Rel { assets: string[]; body: string }
export interface AnalyzeIO {
  newId(): string;
  release(id: string): Promise<Rel | null>;
  dispatch(id: string, payload: unknown): Promise<void>;
  read(id: string, name: string): Promise<Uint8Array>;
  write(id: string, name: string, text: string): Promise<void>; // add or replace a release file
  remove(id: string): Promise<void>;
  whisper?: (audio: Uint8Array) => Promise<unknown>;
  sleep(ms: number): Promise<void>;
  now(): number;
  /** Optional: why the run for this id failed (null = no failed run known). Checked once, when the wait ends with no release. */
  failure?(id: string): Promise<string | null>;
}
export interface AnalyzeArgs { job_id?: string; url?: string; script?: string; id?: string; start?: number; end?: number; before?: string; ear?: "basic" | "models" }
export type AnalyzeResult =
  | { status: "running"; id: string; step: string }
  | { status: "done"; text: string; images: { name: string; bytes: Uint8Array }[] };

interface State { words: HeardWord[]; segments: TSegment[]; done: number; failed: string | null }
type Heard = { words: HeardWord[] };

const WAIT_MS = 80_000, POLL_MS = 6000;
const CHUNKS_PER_CALL = 10; // keeps one call under the Worker's subrequest limit
const ID_RE = /^[a-f0-9]{32}$/;

/** Ids of the follow-up runs (fallback, second model), made from the main id. */
export const sibling = (id: string, n: number): string => id.slice(0, 31) + ((parseInt(id[31], 16) + n) % 16).toString(16);

const json = async <T>(io: AnalyzeIO, id: string, name: string): Promise<T> => JSON.parse(new TextDecoder().decode(await io.read(id, name))) as T;

async function waitFor(io: AnalyzeIO, id: string, deadline: number): Promise<Rel | null> {
  for (;;) {
    const rel = await io.release(id);
    if (rel) return rel;
    if (io.now() + POLL_MS > deadline) {
      const failed = await io.failure?.(id);
      if (failed) throw new Error(`Analysis run failed: ${failed}`);
      return null;
    }
    await io.sleep(POLL_MS);
  }
}

/** Start a follow-up run once (a marker file on the main release remembers it) and wait for it. */
async function followUp(io: AnalyzeIO, main: Rel, id: string, n: number, payload: unknown, deadline: number): Promise<Rel | null> {
  const other = sibling(id, n), marker = `started_${n}.txt`;
  if (!main.assets.includes(marker)) {
    const existing = await io.release(other);
    if (existing) return existing;
    await io.dispatch(other, payload);
    await io.write(id, marker, other);
    main.assets.push(marker);
  }
  return waitFor(io, other, deadline);
}

async function cloudflareWords(io: AnalyzeIO, id: string, rel: Rel): Promise<State> {
  const state: State = rel.assets.includes("cf.json") ? await json<State>(io, id, "cf.json") : { words: [], segments: [], done: 0, failed: null };
  if (!io.whisper) return { ...state, failed: "no AI binding" };
  const chunks = await json<(ChunkPlan & { file: string })[]>(io, id, "chunks.json");
  if (state.failed || state.done >= chunks.length) return state;
  for (const chunk of chunks.slice(state.done, state.done + CHUNKS_PER_CALL)) {
    try {
      const parsed = parseWhisper(await io.whisper(await io.read(id, chunk.file)), chunk.start);
      for (const w of parsed.words) {
        // a word inside a doubtful segment gets low confidence, so a mismatch there is 'unsure'
        const seg = parsed.segments.find((s) => w.start >= s.start - 0.05 && w.start <= s.end);
        const weak = seg && ((seg.avgLogprob ?? 0) < -0.8 || (seg.noSpeechProb ?? 0) > 0.6);
        state.words.push(weak ? { ...w, prob: 0.5 } : w);
      }
      state.segments.push(...parsed.segments);
      state.done++;
    } catch (error) {
      state.failed = `${isQuotaError(error) ? "quota used up" : "call failed"}: ${String((error as Error)?.message ?? error).slice(0, 150)}`;
      break;
    }
  }
  state.done = state.done || 0;
  await io.write(id, "cf.json", JSON.stringify(state));
  if (!rel.assets.includes("cf.json")) rel.assets.push("cf.json");
  return state.failed || state.done >= chunks.length ? state : { ...state, done: -1 };
}

function timedText(words: HeardWord[], max = 5000): string {
  const lines: string[] = [];
  for (let i = 0; i < words.length; i += 12) {
    lines.push(`[${words[i].start.toFixed(1)}] ${words.slice(i, i + 12).map((w) => w.text).join(" ")}`);
  }
  const text = lines.join("\n");
  return text.length > max ? `${text.slice(0, max)}\n...(transcript cut)` : text;
}

/** Speech speed from word times: overall, and while speaking (pauses over 0.5 s left out). */
export function speed(words: HeardWord[]): string | null {
  if (words.length < 5) return null;
  const span = words[words.length - 1].end - words[0].start;
  let gaps = 0;
  for (let i = 1; i < words.length; i++) {
    const gap = words[i].start - words[i - 1].end;
    if (gap > 0.5) gaps += gap;
  }
  if (span - gaps <= 0) return null;
  return `speed: ${Math.round((words.length / span) * 60)} words/min, ${Math.round((words.length / (span - gaps)) * 60)} without long pauses`;
}

interface SoundEv { tag: string; start: number; end: number }
const NOT_SPEECH = new Set(["applause", "music", "cheering", "laughter"]);

/** Words whose middle falls inside applause, music, cheering or laughter: Whisper often invents words there. */
export function wordsOverSounds(words: HeardWord[], sounds: SoundEv[]): string | null {
  const spans = sounds.filter((s) => NOT_SPEECH.has(s.tag));
  const inside = (w: HeardWord) => spans.filter((s) => (w.start + w.end) / 2 >= s.start && (w.start + w.end) / 2 <= s.end);
  const hit = words.filter((w) => inside(w).length > 0);
  if (!hit.length) return null;
  const tags = [...new Set(hit.flatMap((w) => inside(w).map((s) => s.tag)))].join("/");
  return `UNSURE words: ${hit.length} of ${words.length} heard at ${hit[0].start.toFixed(1)}-${hit[hit.length - 1].end.toFixed(1)} s while the sound check found ${tags}; Whisper may invent words there`;
}

/** Speech lines for the ear check: a new line after a pause over 0.6 s or when one runs past 12 s; at most 60. */
export function earLines(words: HeardWord[], pause = 0.6, longest = 12, cap = 60): { start: number; length: number; text: string }[] {
  const lines: { start: number; length: number; text: string }[] = [];
  let cur: HeardWord[] = [];
  const flush = () => {
    if (!cur.length) return;
    const start = cur[0].start, end = cur[cur.length - 1].end;
    if (end - start >= 0.5) lines.push({ start: +start.toFixed(2), length: +(end - start).toFixed(2), text: cur.map((w) => w.text.trim()).join(" ").slice(0, 200) });
    cur = [];
  };
  for (const w of words) {
    const last = cur[cur.length - 1];
    if (last && (w.start - last.end > pause || w.end - cur[0].start > longest)) flush();
    cur.push(w);
  }
  flush();
  return lines.slice(0, cap);
}

function diffLine(d: Diff): string {
  const what = d.type === "missing" ? `missing '${d.scriptWord}'` : d.type === "extra" ? `extra '${d.heardWord}'` : `'${d.scriptWord}' heard as '${d.heardWord}'`;
  const second = d.second === "agrees" ? " (2nd model agrees)" : "";
  return `- ${d.at.toFixed(1)} s: ${what}${d.unsure ? ` UNSURE${d.why ? `, ${d.why}` : ""}` : second}`;
}

export async function runAnalyze(io: AnalyzeIO, args: AnalyzeArgs): Promise<AnalyzeResult> {
  if (!args.job_id === !args.url) throw new Error("Give job_id or url (one of them).");
  if (args.job_id && !ID_RE.test(args.job_id)) throw new Error("Bad job_id.");
  if (args.url && !args.url.startsWith("https://")) throw new Error("url must be https.");
  if (args.id && !ID_RE.test(args.id)) throw new Error("Bad id.");
  if (args.start !== undefined && !(args.start >= 0)) throw new Error("start must be 0 or more (seconds).");
  if (args.end !== undefined && !(args.end > (args.start ?? 0))) throw new Error("end must be after start (seconds).");
  const zoom = args.start === undefined && args.end === undefined ? {} : { start: args.start, end: args.end };
  const source = args.job_id ? { job_id: args.job_id } : { url: args.url };
  const before = args.before === undefined ? undefined
    : ID_RE.test(args.before) ? { job_id: args.before }
    : args.before.startsWith("https://") ? { url: args.before } : null;
  if (before === null) throw new Error("before must be a job_id or https url.");
  if (before && (args.script || args.start !== undefined || args.end !== undefined)) throw new Error("Compare takes no script, start or end.");
  if (before && args.ear) throw new Error("Compare takes no ear option.");
  const deadline = io.now() + WAIT_MS;
  let id = args.id;
  if (!id) {
    id = io.newId();
    await io.dispatch(id, before ? { source, before, mode: "compare" } : { source, mode: "measure", ...zoom });
  }
  const running = (step: string): AnalyzeResult => ({ status: "running", id: id!, step });
  const rel = await waitFor(io, id, deadline);
  if (!rel) return running("measuring");
  if (before && rel.assets.includes("compare.json")) {
    const images: { name: string; bytes: Uint8Array }[] = [];
    for (const name of ["before_frames.jpg", "after_frames.jpg"]) {
      if (rel.assets.includes(name)) images.push({ name, bytes: await io.read(id, name) });
    }
    await io.remove(id);
    return { status: "done", text: rel.body.trim(), images };
  }
  if (!rel.assets.includes("report.json")) {
    await io.remove(id);
    throw new Error(`Analysis failed: ${rel.body.slice(0, 500)}`);
  }

  const out: string[] = [rel.body.replace(/\nimages:.*$/m, "").trim()];
  let heard: HeardWord[] | null = null;
  if (rel.assets.includes("chunks.json")) {
    let words: HeardWord[] | null = null;
    let used = "Cloudflare whisper-large-v3-turbo";
    const cf = await cloudflareWords(io, id, rel);
    if (cf.done === -1) return running("transcribing");
    if (!cf.failed) words = cf.words;
    else {
      const fb = await followUp(io, rel, id, 1, { source, mode: "fallback", ...zoom }, deadline);
      if (!fb) return running("fallback transcript");
      if (fb.assets.includes("transcript.json")) {
        words = (await json<Heard>(io, sibling(id, 1), "transcript.json")).words;
        used = `faster-whisper small.en on GitHub (Cloudflare ${cf.failed})`;
      } else out.push(`TRANSCRIPT: not available. Cloudflare ${cf.failed}; fallback: ${fb.body.slice(0, 200)}`);
    }
    if (words) {
      heard = words;
      const pace = speed(words);
      if (pace) out.push(pace);
      out.push(`TRANSCRIPT (${used}):\n${words.length ? timedText(words) : "no words heard"}`);
      try {
        const note = wordsOverSounds(words, (await json<{ sounds?: SoundEv[] }>(io, id, "report.json")).sounds ?? []);
        if (note) out.push(note);
      } catch { /* no sound events: the transcript stands as it is */ }
      if (args.script?.trim()) {
        const result = compareToScript(args.script, words);
        let diffs = result.diffs;
        let note = "";
        if (diffs.some((d) => !d.unsure)) {
          const second = await followUp(io, rel, id, 2, { source, mode: "second", ...zoom }, deadline);
          if (!second) return running("second model check");
          if (second.assets.includes("second.json")) diffs = crossCheck(diffs, (await json<Heard>(io, sibling(id, 2), "second.json")).words);
          else {
            diffs = diffs.map((d) => ({ ...d, unsure: true, why: d.why ?? "second model did not run" }));
            note = `\nsecond model failed: ${second.body.slice(0, 150)}`;
          }
        }
        const faults = diffs.filter((d) => !d.unsure), unsure = diffs.filter((d) => d.unsure);
        out.push([
          `SCRIPT MATCH: ${result.matched}/${result.scriptWords} words; ${faults.length} fault(s), ${unsure.length} unsure`,
          ...faults.slice(0, 40).map(diffLine),
          ...unsure.slice(0, 20).map(diffLine),
        ].join("\n") + note);
      }
    }
    if (args.ear) {
      const lines = words ? earLines(words) : [];
      if (!lines.length) out.push("EAR REPORT: skipped, no spoken words were heard.");
      else {
        const ear = await followUp(io, rel, id, 3, { source, mode: "ear", lines, models: args.ear === "models" }, deadline);
        if (!ear) return running("ear check");
        out.push(ear.assets.includes("ear.txt")
          ? `EAR REPORT (numbers only, judge the voice by ear):\n${new TextDecoder().decode(await io.read(sibling(id, 3), "ear.txt")).trim()}`
          : `EAR REPORT: not available. ${ear.body.slice(0, 200)}`);
      }
    }
  } else out.push("TRANSCRIPT: the file has no sound.");

  try {
    const spans = (await json<{ timeline?: Span[] }>(io, id, "report.json")).timeline;
    if (spans?.length) out.push(timelineText(spans, heard));
  } catch { /* no timeline: the rest of the report still stands */ }

  const images: { name: string; bytes: Uint8Array }[] = [];
  for (const name of ["spectrogram.jpg", "frames.jpg", "problems.jpg"]) {
    if (rel.assets.includes(name)) images.push({ name, bytes: await io.read(id, name) });
  }
  for (const n of [0, 1, 2, 3]) {
    if (n === 0 || rel.assets.includes(`started_${n}.txt`)) await io.remove(n === 0 ? id : sibling(id, n));
  }
  return { status: "done", text: out.join("\n\n"), images };
}
