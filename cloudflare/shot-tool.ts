// screenshot: runs .github/workflows/screenshot.yml and returns the jpg to the model.
import type { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { z } from "zod";
import { ok, fail, gh, ghJson, defRef, type RepoEnv } from "./repo-tools.js";

type Release = { id: number; body?: string; assets: { name: string; url: string }[] };

const sleep = (ms: number) => new Promise<void>((resolve) => setTimeout(resolve, ms));

export function registerShotTool(server: McpServer, env: RepoEnv, readImage: (apiUrl: string) => Promise<string>): void {
  server.registerTool("screenshot", {
    description:
      "Screenshot (WebGL works) of a url or repo HTML file, plus console errors. ~1 min; if only job_id returns, call again with it.",
    inputSchema: {
      url: z.string().max(2000).optional(),
      path: z.string().max(300).optional(),
      ref: z.string().optional().describe("Default dev"),
      width: z.number().optional().describe("1280; phone 390"),
      height: z.number().optional(),
      full_page: z.boolean().optional(),
      wait_ms: z.number().optional(),
      time: z.number().optional().describe("seek(time)"),
      job_id: z.string().optional(),
    },
  }, async ({ job_id, ref, ...spec }) => {
    try {
      let jobId = job_id;
      if (jobId && !/^[a-f0-9]{32}$/.test(jobId)) throw new Error("Bad job_id.");
      if (!jobId) {
        if (!spec.url === !spec.path) throw new Error("Give url or path (one of them).");
        jobId = crypto.randomUUID().replaceAll("-", "");
        await gh(env, "/actions/workflows/screenshot.yml/dispatches", {
          method: "POST",
          body: JSON.stringify({ ref: defRef(env), inputs: { job_id: jobId, payload: JSON.stringify(spec), ref: ref || "dev" } }),
        });
      }
      const tag = `shot-${jobId}`;
      const deadline = Date.now() + 85_000;
      let release: Release | null = null;
      while (!release && Date.now() < deadline) {
        await sleep(6000);
        release = await ghJson<Release>(env, `/releases/tags/${tag}`).catch(() => null);
      }
      if (!release) return ok(JSON.stringify({ job_id: jobId, status: "running", hint: "call screenshot with only this job_id" }));
      const shot = release.assets.find((asset) => asset.name === "shot.jpg");
      const data = shot ? await readImage(shot.url) : null;
      await gh(env, `/releases/${release.id}`, { method: "DELETE" }).catch(() => undefined);
      await gh(env, `/git/refs/tags/${tag}`, { method: "DELETE" }).catch(() => undefined);
      const report = (release.body ?? "").slice(0, 3000);
      if (!data) return fail(new Error(`Screenshot failed:\n${report}`));
      return {
        content: [
          { type: "image" as const, data, mimeType: "image/jpeg" },
          { type: "text" as const, text: report },
        ],
      };
    } catch (error) {
      return fail(error);
    }
  });
}
