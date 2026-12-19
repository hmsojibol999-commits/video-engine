// Pure text view of GitHub releases for the read-only gh_releases tool (no network code here).
export interface RelAsset { name: string; size: number; state?: string; updated_at?: string }
export interface RelInfo { tag_name: string; draft: boolean; prerelease: boolean; created_at: string; body?: string | null; assets: RelAsset[] }

/** One line per release plus one per file: tag, flags, time, then file name, size, state (open = still uploading). */
export function formatReleases(rels: RelInfo[], bodyMax = 0): string {
  if (!rels.length) return "no releases match";
  return rels.map((r) => {
    const flags = [r.draft ? "draft" : "", r.prerelease ? "prerelease" : ""].filter(Boolean).join(",");
    const head = `${r.tag_name}${flags ? ` [${flags}]` : ""} ${r.created_at} ${r.assets.length} file(s)`;
    const files = r.assets.map((a) => `  - ${a.name} ${a.size} B${a.state && a.state !== "uploaded" ? ` STATE=${a.state}` : ""}`);
    const body = bodyMax > 0 && r.body?.trim() ? [`  body: ${r.body.trim().slice(0, bodyMax)}`] : [];
    return [head, ...files, ...body].join("\n");
  }).join("\n");
}

export const TEXT_ASSET = /\.(json|txt|md|log|csv|srt|vtt)$/i;
