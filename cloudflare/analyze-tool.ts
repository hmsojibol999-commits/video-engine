// analyze_media: runs .github/workflows/analyze-media.yml and Cloudflare Whisper (flow: src/analyze-flow.ts).
import type { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { z } from "zod";
import { runAnalyze, type AnalyzeIO } from "../src/analyze-flow.js";
import { ok, fail, gh, ghJson, defRef, type RepoEnv } from "./repo-tools.js";

type Release = { id: number; body?: string; upload_url: string; assets: { id: number; name: string; url: string; state?: string }[] };
type Ai = { run(model: string, input: Record<string, unknown>): Promise<any> };

const MODEL = "@cf/openai/whisper-large-v3-turbo";

export function registerAnalyzeTool(
  server: McpServer, env: RepoEnv & { AI?: Ai },
  readAsset: (apiUrl: string) => Promise<Uint8Array>, toBase64: (bytes: Uint8Array) => string,
): void {
  server.registerTool("analyze_media", {
    description: "Check audio/video: words, script, sound. start/end: zoom (s); before: compare; ear: voice numbers. If running, add id.",
    inputSchema: {
      job_id: z.string().optional(), url: z.string().max(2000).optional(),
      script: z.string().max(20000).optional(), ear: z.enum(["basic", "models"]).optional(),
      id: z.string().optional(), start: z.number().optional(), end: z.number().optional(), before: z.string().optional(),
    },
  }, async (args) => {
    try {
      const known = new Map<string, Release>();
      const find = async (id: string) => {
        const rel = await ghJson<Release>(env, `/releases/tags/analyze-${id}`).catch(() => null);
        if (rel) known.set(id, rel);
        return rel;
      };
      const assetOf = async (id: string, name: string) => (known.get(id) ?? await find(id))?.assets.find((a) => a.name === name);
      const noCf = typeof args.url === "string" && args.url.endsWith("#nocf"); // test switch: forces the Cloudflare-failure fallback (see HANDOFF.md)
      const io: AnalyzeIO = {
        newId: () => crypto.randomUUID().replaceAll("-", ""),
        release: async (id) => {
          const rel = await find(id);
          return rel ? { assets: rel.assets.map((a) => a.name), body: rel.body ?? "" } : null;
        },
        dispatch: async (id, payload) => {
          const inputs = { job_id: id, payload: JSON.stringify(payload), ref: defRef(env) };
          await gh(env, "/actions/workflows/analyze-media.yml/dispatches", { method: "POST", body: JSON.stringify({ ref: defRef(env), inputs }) });
        },
        read: async (id, name) => {
          // A listed file can still 404 while the runner uploads it (state open) or after it was replaced: retry with a fresh listing.
          let last = `Missing analysis file ${name}.`;
          for (let attempt = 0; attempt < 4; attempt++) {
            if (attempt > 0) { await new Promise((resolve) => setTimeout(resolve, 1500)); known.delete(id); }
            const asset = await assetOf(id, name);
            if (!asset) { last = `Missing analysis file ${name}.`; continue; }
            if (asset.state && asset.state !== "uploaded") { last = `File ${name} is still uploading (${asset.state}).`; continue; }
            try { return await readAsset(asset.url); }
            catch (error) { last = `${(error as Error).message} File ${name} of analyze-${id}.`; }
          }
          throw new Error(last);
        },
        write: async (id, name, text) => {
          const old = await assetOf(id, name);
          if (old) await gh(env, `/releases/assets/${old.id}`, { method: "DELETE" });
          const rel = known.get(id)!;
          const response = await fetch(`${rel.upload_url.split("{")[0]}?name=${encodeURIComponent(name)}`, {
            method: "POST",
            headers: { Authorization: `Bearer ${env.GH_TOKEN}`, "Content-Type": "application/octet-stream", "User-Agent": "docuvideo-mcp-worker" },
            body: text,
          });
          if (!response.ok) throw new Error(`Could not save ${name} (${response.status}).`);
          const saved = (await response.json()) as Release["assets"][number];
          rel.assets = [...rel.assets.filter((a) => a.name !== name), saved];
        },
        remove: async (id) => {
          const rel = known.get(id) ?? await find(id);
          if (!rel) return;
          await gh(env, `/releases/${rel.id}`, { method: "DELETE" }).catch(() => undefined);
          await gh(env, `/git/refs/tags/analyze-${id}`, { method: "DELETE" }).catch(() => undefined);
        },
        whisper: noCf
          ? async () => { throw new Error("quota test: Cloudflare turned off by #nocf in the url"); }
          : env.AI
            ? (audio) => env.AI!.run(MODEL, { audio: toBase64(audio), language: "en", condition_on_previous_text: false })
            : undefined,
        failure: async (id) => {
          // The run is named "Analyze <id>" (run-name in analyze-media.yml). A failed run makes no release, so without this the tool says "measuring" forever.
          const runs = await ghJson<{ workflow_runs: { id: number; display_title: string; status: string; conclusion: string | null }[] }>(env, "/actions/workflows/analyze-media.yml/runs?per_page=30").catch(() => null);
          const run = runs?.workflow_runs.find((r) => r.display_title === `Analyze ${id}`);
          if (!run || run.status !== "completed" || run.conclusion === "success") return null;
          return `run ${run.id} ended ${run.conclusion ?? "unknown"}. Open it with gh_runs.`;
        },
        sleep: (ms) => new Promise<void>((resolve) => setTimeout(resolve, ms)),
        now: () => Date.now(),
      };
      const result = await runAnalyze(io, args);
      if (result.status === "running") return ok(JSON.stringify({ ...result, hint: "call analyze_media again with the same arguments plus this id" }));
      return {
        content: [
          ...result.images.map((image) => ({ type: "image" as const, data: toBase64(image.bytes), mimeType: "image/jpeg" })),
          { type: "text" as const, text: result.text },
        ],
      };
    } catch (error) {
      return fail(error);
    }
  });
}
