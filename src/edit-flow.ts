// Pure helpers for the edit_media tool (project video-editor-engine). No Cloudflare or GitHub code here.
export const MEDIA_ID_RE = /^media-[0-9a-z-]{4,40}$/;
export const JOB_ID_RE = /^[a-f0-9]{32}$/;
export const MODES = ["probe", "transcribe", "render", "share"];
// A public copy of one result (mode share) lives in its own release with this tag.
export const SHARE_ID_RE = /^share-[a-f0-9]{16}$/;
const SHARE_FILE_RE = /^result-[a-f0-9]{32}-[A-Za-z0-9_-]{1,60}\.mp4$/;
export const PAYLOAD_MAX = 60_000;

// Import by link (project media-io-and-briefing task 3): Google Drive 'Anyone with the link' only (verified with gdown, CAPABILITIES.md).
const DRIVE_ID_RE = /^[A-Za-z0-9_-]{20,80}$/;
const IMPORT_NAME_RE = /^[A-Za-z0-9][A-Za-z0-9_.-]{0,58}\.(mp4|mov|m4v|mkv|webm|jpg|jpeg|png)$/i;

// Cuts the file id out of a Drive link (/file/d/ID/..., open?id=ID, uc?id=ID) or accepts a bare id. gdown has no --fuzzy, so we do it here.
export function driveId(link: string): string | null {
  const s = link.trim();
  if (DRIVE_ID_RE.test(s)) return s;
  let u: URL;
  try { u = new URL(s); } catch { return null; }
  if (u.protocol !== "https:" || (u.hostname !== "drive.google.com" && u.hostname !== "docs.google.com")) return null;
  const id = u.pathname.match(/\/d\/([A-Za-z0-9_-]{20,80})/)?.[1] ?? u.searchParams.get("id");
  return id && DRIVE_ID_RE.test(id) ? id : null;
}

// Checks an import request: payload {url, name?}. Returns what the runner needs (the id, never the whole link).
export function checkImport(payload: string | undefined): { drive_id: string; name: string } {
  let parsed: unknown;
  try { parsed = JSON.parse(payload ?? ""); } catch { throw new Error('import needs payload {"url":"<Drive link>","name":"clip.mp4"} written as text.'); }
  if (typeof parsed !== "object" || parsed === null || Array.isArray(parsed)) throw new Error('import needs payload {"url":"<Drive link>","name":"clip.mp4"} written as text.');
  const { url, name } = parsed as { url?: unknown; name?: unknown };
  const id = typeof url === "string" ? driveId(url) : null;
  if (!id) throw new Error("url must be a Google Drive share link (set to 'Anyone with the link'); other links are not supported yet.");
  const fileName = name === undefined ? "clip.mp4" : String(name);
  if (!IMPORT_NAME_RE.test(fileName)) throw new Error("name must be a plain file name ending .mp4 .mov .m4v .mkv .webm .jpg .jpeg or .png (letters, digits, _ . -).");
  return { drive_id: id, name: fileName };
}

// Picks the one release a media id names. Drafts and published releases both count; two with one tag is an error (seen 2026-12-14: edit_media took the first).
export type MediaRelease = { tag_name: string; draft: boolean; assets: { name: string }[] };
export function pickMedia<T extends MediaRelease>(all: T[], mediaId: string): T {
  if (!MEDIA_ID_RE.test(mediaId)) throw new Error("media_id must look like media-261213-ab12cd34ef56.");
  const same = all.filter((r) => r.tag_name === mediaId);
  if (!same.length) throw new Error(`No media release ${mediaId} (deleted or wrong id; the tag must be lowercase and start with media-). Call edit_media list.`);
  if (same.length > 1) {
    const what = same.map((r, i) => `#${i + 1} ${r.draft ? "draft" : "published"}: ${r.assets.map((a) => a.name).join(", ") || "no files"}`).join("; ");
    throw new Error(`${same.length} releases share the tag ${mediaId} (${what}). Delete the extra one on the GitHub releases page, or import the file again to get a new id.`);
  }
  return same[0];
}

// media-yymmdd-<12 hex>: same shape termux_upload.sh makes.
export function newMediaId(now: Date, hex: string): string {
  return `media-${now.toISOString().slice(2, 10).replaceAll("-", "")}-${hex.slice(0, 12)}`;
}

export type StartArgs = { mode?: string; media_id?: string; payload?: string };

// Checks a start request before anything is dispatched. Throws a short message the user or Claude can act on.
export function checkStart(args: StartArgs): { mode: string; mediaId: string; payload: string } {
  const mode = args.mode ?? "";
  if (!MODES.includes(mode)) throw new Error("mode must be probe, transcribe, render or share.");
  const mediaId = args.media_id ?? "";
  if (!MEDIA_ID_RE.test(mediaId)) throw new Error("media_id must look like media-261213-ab12cd34ef56 (printed by termux_upload.sh).");
  const payload = args.payload ?? "{}";
  if (payload.length > PAYLOAD_MAX) throw new Error(`payload is ${payload.length} chars, max ${PAYLOAD_MAX}.`);
  let parsed: unknown;
  try { parsed = JSON.parse(payload); } catch { throw new Error("payload must be a JSON object written as text."); }
  if (typeof parsed !== "object" || parsed === null || Array.isArray(parsed)) throw new Error("payload must be a JSON object written as text.");
  if (mode === "render") {
    const plan = (parsed as { plan?: unknown }).plan;
    if (typeof plan !== "object" || plan === null || Array.isArray(plan)) throw new Error("render needs payload.plan (an object).");
  }
  if (mode === "share") {
    const file = (parsed as { file?: unknown }).file;
    if (typeof file !== "string" || !SHARE_FILE_RE.test(file)) throw new Error('share needs payload {"file":"result-<job id>-<name>.mp4"}: a rendered video of this draft.');
  }
  return { mode, mediaId, payload };
}

export type ResultFiles = { status: boolean; texts: string[]; images: string[]; others: string[] };

// Sorts the files one job stored in the draft (named result-<job id>-<name>) into what Claude can read.
export function resultFiles(assetNames: string[], id: string): ResultFiles {
  const prefix = `result-${id}-`;
  const mine = assetNames.filter((n) => n.startsWith(prefix)).map((n) => n.slice(prefix.length));
  const skipped = ["status.json", "transcript.json", "probe.json"];
  return {
    status: mine.includes("status.json"),
    texts: mine.filter((n) => /\.(txt|json)$/.test(n) && !skipped.includes(n)),
    images: mine.filter((n) => /\.jpg$/.test(n)),
    others: mine.filter((n) => !/\.(txt|json|jpg)$/.test(n)),
  };
}
