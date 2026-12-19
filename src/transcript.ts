// Transcript helpers for analyze_media (task 4). Pure code, no Cloudflare types: the Worker passes in a `run` function
// that calls env.AI.run("@cf/openai/whisper-large-v3-turbo", { audio: base64 }) for one chunk.
// The real response shape was read in the official docs, not yet seen live, so the parser accepts word/text keys.

export interface TWord { text: string; start: number; end: number }
export interface TSegment { start: number; end: number; avgLogprob: number | null; noSpeechProb: number | null }
export interface ChunkPlan { start: number; end: number }
export interface Transcript {
  source: "cloudflare";
  words: TWord[];
  segments: TSegment[];
  failedChunks: { start: number; end: number; reason: string; quota: boolean }[];
}

const num = (v: unknown): number | null => (typeof v === "number" && Number.isFinite(v) ? v : null);

/** Cut points go into silences near the target length, so a word is not split in half. */
export function planChunks(duration: number, silences: { start: number; end: number }[], target = 60, max = 90): ChunkPlan[] {
  const plan: ChunkPlan[] = [];
  let begin = 0;
  while (duration - begin > max) {
    const goal = begin + target;
    const limit = begin + max;
    let cut = goal;
    let best = Infinity;
    for (const s of silences) {
      const mid = (s.start + s.end) / 2;
      if (mid <= begin + 5 || mid >= limit) continue;
      const gap = Math.abs(mid - goal);
      if (gap < best) { best = gap; cut = mid; }
    }
    // no silence in range: cut at the target (a word may be split; the result says so through lower confidence)
    plan.push({ start: begin, end: cut });
    begin = cut;
  }
  plan.push({ start: begin, end: duration });
  return plan;
}

/** Read one Whisper answer and move its times by the chunk's start. */
export function parseWhisper(result: any, offset: number): { words: TWord[]; segments: TSegment[] } {
  const words: TWord[] = [];
  const segments: TSegment[] = [];
  const list: any[] = Array.isArray(result?.segments) ? result.segments : [];
  for (const seg of list) {
    const segWords: any[] = Array.isArray(seg?.words) ? seg.words : [];
    const s = num(seg?.start), e = num(seg?.end);
    if (s !== null && e !== null) {
      segments.push({ start: s + offset, end: e + offset, avgLogprob: num(seg?.avg_logprob), noSpeechProb: num(seg?.no_speech_prob) });
    }
    for (const w of segWords) {
      const text = String(w?.word ?? w?.text ?? "").trim();
      const ws = num(w?.start), we = num(w?.end);
      if (text && ws !== null && we !== null) words.push({ text, start: ws + offset, end: we + offset });
    }
  }
  // some answers have only top-level words
  if (!words.length && Array.isArray(result?.words)) {
    for (const w of result.words) {
      const text = String(w?.word ?? w?.text ?? "").trim();
      const ws = num(w?.start), we = num(w?.end);
      if (text && ws !== null && we !== null) words.push({ text, start: ws + offset, end: we + offset });
    }
  }
  return { words, segments };
}

/** A quota or rate-limit failure means: switch to the fallback source (task 5). */
export function isQuotaError(err: unknown): boolean {
  const msg = String((err as any)?.message ?? err ?? "").toLowerCase();
  return /quota|neuron|rate.?limit|too many requests|429|4006|daily/.test(msg);
}

/**
 * Transcribe every chunk with `run`. A failed chunk is recorded, never guessed. Chunks go one after another
 * (simple and gentle on the free quota); after a quota error the rest are not tried.
 */
export async function transcribeChunks(
  plan: ChunkPlan[],
  run: (chunk: ChunkPlan, index: number) => Promise<unknown>,
): Promise<Transcript> {
  const out: Transcript = { source: "cloudflare", words: [], segments: [], failedChunks: [] };
  let stop = false;
  for (let i = 0; i < plan.length; i++) {
    const chunk = plan[i];
    if (stop) {
      out.failedChunks.push({ ...chunk, reason: "skipped after quota error", quota: true });
      continue;
    }
    try {
      const parsed = parseWhisper(await run(chunk, i), chunk.start);
      out.words.push(...parsed.words);
      out.segments.push(...parsed.segments);
    } catch (err) {
      const quota = isQuotaError(err);
      out.failedChunks.push({ ...chunk, reason: String((err as any)?.message ?? err).slice(0, 200), quota });
      if (quota) stop = true;
    }
  }
  out.words.sort((a, b) => a.start - b.start);
  return out;
}
