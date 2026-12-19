// find_asset: free asset search inside the Worker (no keys, no extra connector).
import type { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { z } from "zod";
import { ok, fail } from "./repo-tools.js";

const AGENT = "docuvideo-mcp-worker (https://github.com/hmsojibol999-commits/control-center)";

async function getJson<T>(url: string): Promise<T> {
  const response = await fetch(url, { headers: { "User-Agent": AGENT, Accept: "application/json" } });
  if (!response.ok) throw new Error(`${new URL(url).host} answered ${response.status}${response.status === 429 ? " (rate limit, try later)" : ""}`);
  return (await response.json()) as T;
}

// CC0 files on Wikimedia Commons, used when Openverse is rate limited (shared Cloudflare addresses).
async function commonsPhotos(query: string, max: number): Promise<string> {
  type Page = { title: string; imageinfo?: { url: string; thumburl?: string; width: number; height: number }[] };
  const search = encodeURIComponent(`${query} filetype:bitmap haswbstatement:P275=Q6938433`);
  const data = await getJson<{ query?: { pages?: Record<string, Page> } }>(
    `https://commons.wikimedia.org/w/api.php?action=query&format=json&generator=search&gsrnamespace=6&gsrlimit=${max}&gsrsearch=${search}&prop=imageinfo&iiprop=url%7Csize&iiurlwidth=1600`,
  );
  const lines = Object.values(data.query?.pages ?? {}).flatMap((page) => {
    const info = page.imageinfo?.[0];
    return info ? [`${info.thumburl ?? info.url} original ${info.width}x${info.height} cc0 ${page.title.replace(/^File:/, "").slice(0, 60)}`] : [];
  });
  return lines.join("\n") || "No photos found.";
}

export async function findAssets(source: string, query: string, limit = 8): Promise<string> {
  const q = encodeURIComponent(query);
  const max = Math.min(Math.max(Math.trunc(limit), 1), 20);
  if (source === "icon") {
    type Found = { icons: string[]; collections: Record<string, { license?: { spdx?: string; title?: string } }> };
    const data = await getJson<Found>(`https://api.iconify.design/search?query=${q}&limit=32`);
    const lines = data.icons.slice(0, max).map((id) => {
      const [prefix, name] = id.split(":");
      const license = data.collections[prefix]?.license;
      return `https://api.iconify.design/${prefix}/${name}.svg (${license?.spdx || license?.title || "license unknown"})`;
    });
    return lines.join("\n") || "No icons found.";
  }
  if (source === "photo") {
    type Photos = { results: { url: string; license: string; width?: number; height?: number; title?: string }[] };
    let data: Photos;
    try {
      data = await getJson<Photos>(`https://api.openverse.org/v1/images/?q=${q}&license=cc0,pdm&page_size=${max}`);
    } catch {
      return commonsPhotos(query, max);
    }
    const lines = data.results.map((r) => `${r.url} ${r.width ?? "?"}x${r.height ?? "?"} ${r.license} ${(r.title ?? "").slice(0, 60)}`);
    return lines.join("\n") || "No photos found.";
  }
  const types: Record<string, string> = { model: "models", texture: "textures", hdri: "hdris" };
  if (!types[source]) throw new Error("source must be icon, photo, model, texture or hdri.");
  type Asset = { name: string; tags?: string[]; categories?: string[]; download_count?: number };
  const all = await getJson<Record<string, Asset>>(`https://api.polyhaven.com/assets?t=${types[source]}`);
  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  const named = ([id, a]: [string, Asset]) => words.every((w) => `${id} ${a.name}`.toLowerCase().includes(w));
  const hits = Object.entries(all)
    .filter(([id, a]) => {
      const text = [id, a.name, ...(a.tags ?? []), ...(a.categories ?? [])].join(" ").toLowerCase();
      return words.every((w) => text.includes(w));
    })
    .sort((a, b) => Number(named(b)) - Number(named(a)) || (b[1].download_count ?? 0) - (a[1].download_count ?? 0))
    .slice(0, max);
  if (!hits.length) return "Nothing found on Poly Haven; try one simple word.";
  const lines = hits.map(([id, a]) => `${id}: ${a.name} (files: https://api.polyhaven.com/files/${id})`);
  return `From Poly Haven (CC0):\n${lines.join("\n")}`;
}

export function registerAssetTool(server: McpServer): void {
  server.registerTool("find_asset", {
    description: "Search free assets: icon (SVG), photo (public domain), model, texture, hdri (CC0). Returns URLs.",
    inputSchema: {
      source: z.enum(["icon", "photo", "model", "texture", "hdri"]),
      query: z.string().min(1).max(100),
      limit: z.number().optional(),
    },
  }, async ({ source, query, limit }) => {
    try {
      return ok(await findAssets(source, query, limit));
    } catch (error) {
      return fail(error);
    }
  });
}
