// Duplicate-render guard (task 42). Best effort: the Worker keeps a short in-memory list of renders it just started.
// If the same payload comes again while that run is still queued or running, the old job_id is returned instead of starting a second run.
// The list is lost when the Worker restarts: then a duplicate can still start (not a failure, only a wasted run).

export type Started = Map<string, { jobId: string; at: number }>;
export const GUARD_WINDOW_MS = 15 * 60 * 1000;
export const NOT_VISIBLE_MS = 90 * 1000; // a run GitHub does not list yet still counts as running for this long
const ACTIVE = new Set(["queued", "in_progress", "waiting", "requested", "pending"]);

export async function renderKey(payload: string, engineRef: string | undefined, preview: boolean): Promise<string> {
  const data = new TextEncoder().encode(`${preview ? "p" : "f"}|${engineRef ?? ""}|${payload}`);
  const digest = await crypto.subtle.digest("SHA-256", data);
  return Array.from(new Uint8Array(digest), (b) => b.toString(16).padStart(2, "0")).join("");
}

/** Returns the job_id of an identical render that is still active, or null. getStatus gives the GitHub run status, or null if the run is not listed. */
export async function findDuplicate(
  started: Started,
  key: string,
  now: number,
  getStatus: (jobId: string) => Promise<string | null>,
): Promise<string | null> {
  for (const [k, v] of started) if (now - v.at > GUARD_WINDOW_MS) started.delete(k);
  const hit = started.get(key);
  if (!hit) return null;
  let status: string | null;
  try {
    status = await getStatus(hit.jobId);
  } catch {
    return null; // cannot tell: do not block
  }
  const active = status === null ? now - hit.at < NOT_VISIBLE_MS : ACTIVE.has(status);
  if (active) return hit.jobId;
  started.delete(key);
  return null;
}

export function remember(started: Started, key: string, jobId: string, now: number): void {
  started.set(key, { jobId, at: now });
  if (started.size > 200) {
    const oldest = [...started.entries()].sort((a, b) => a[1].at - b[1].at)[0];
    if (oldest) started.delete(oldest[0]);
  }
}
