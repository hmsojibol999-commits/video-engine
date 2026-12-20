// Start/end/total time of a GitHub Actions run and the slow steps (GAPS 12-13, 12-15).
// Pure helper: the `actions` tool passes the run and its jobs; no network here.

export type StepT = { name: string; started_at?: string | null; completed_at?: string | null };
export type JobT = { name: string; started_at?: string | null; completed_at?: string | null; steps?: StepT[] };
export type RunT = { status: string; created_at: string; run_started_at?: string | null; updated_at?: string | null };

const t = (s?: string | null): number => (s ? Date.parse(s) : NaN);
const clock = (ms: number): string => `${new Date(ms).toISOString().slice(11, 19)}Z`;

export function fmtDur(sec: number): string {
  if (!Number.isFinite(sec) || sec < 0) return "?";
  const s = Math.round(sec);
  const m = Math.floor(s / 60);
  return m ? `${m}m ${String(s % 60).padStart(2, "0")}s` : `${s}s`;
}

// Steps shorter than minStep seconds are left out; at most maxSteps (the longest) are shown, in run order.
export function runTimes(run: RunT, jobs: JobT[], now: number = Date.now(), minStep = 5, maxSteps = 12): string {
  const start = t(run.run_started_at ?? run.created_at);
  if (!Number.isFinite(start)) return "";
  const done = run.status === "completed";
  const ends = jobs.map((j) => t(j.completed_at)).filter((x) => Number.isFinite(x));
  const end = done ? (ends.length ? Math.max(...ends) : t(run.updated_at)) : NaN;
  const head = done && Number.isFinite(end)
    ? `time: start ${clock(start)} end ${clock(end)} total ${fmtDur((end - start) / 1000)}`
    : `time: start ${clock(start)} running ${fmtDur((now - start) / 1000)}`;
  const out = [head];
  for (const j of jobs) {
    const js = t(j.started_at);
    if (!Number.isFinite(js)) continue;
    const je = Number.isFinite(t(j.completed_at)) ? t(j.completed_at) : now;
    out.push(`## ${j.name} ${fmtDur((je - js) / 1000)}`);
    const steps: Array<{ i: number; d: number; name: string }> = [];
    (j.steps ?? []).forEach((s, i) => {
      const a = t(s.started_at);
      if (!Number.isFinite(a)) return;
      const b = Number.isFinite(t(s.completed_at)) ? t(s.completed_at) : now;
      const d = (b - a) / 1000;
      if (d >= minStep) steps.push({ i, d, name: s.name });
    });
    const keep = new Set([...steps].sort((x, y) => y.d - x.d).slice(0, maxSteps).map((s) => s.i));
    for (const s of steps) if (keep.has(s.i)) out.push(`  ${fmtDur(s.d)}: ${s.name}`);
  }
  return out.join("\n");
}
