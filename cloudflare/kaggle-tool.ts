// kaggle: runs .github/workflows/kaggle.yml (official Kaggle CLI) and returns its report.
import type { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { z } from "zod";
import { ok, fail, gh, ghJson, defRef, type RepoEnv } from "./repo-tools.js";

type Release = { id: number; body?: string; assets: { name: string; browser_download_url: string }[] };

const sleep = (ms: number) => new Promise<void>((resolve) => setTimeout(resolve, ms));

export function registerKaggleTool(server: McpServer, env: RepoEnv): void {
  server.registerTool("kaggle", {
    description: "Kaggle: quota, run a repo .py, status(slug) with public output links. Slow: recall with job_id.",
    inputSchema: {
      action: z.enum(["quota", "run", "status"]).optional(),
      script: z.string().max(300).optional(),
      ref: z.string().optional(),
      gpu: z.boolean().optional(),
      slug: z.string().optional(),
      job_id: z.string().optional(),
    },
  }, async ({ action, script, ref, gpu, slug, job_id }) => {
    try {
      let jobId = job_id;
      if (jobId && !/^[a-f0-9]{32}$/.test(jobId)) throw new Error("Bad job_id.");
      if (!jobId) {
        if (!action) throw new Error("Give action or job_id.");
        jobId = crypto.randomUUID().replaceAll("-", "");
        const inputs = { job_id: jobId, action, script: script ?? "", ref: ref || "dev", gpu: String(gpu === true), slug: slug ?? "" };
        await gh(env, "/actions/workflows/kaggle.yml/dispatches", { method: "POST", body: JSON.stringify({ ref: defRef(env), inputs }) });
      }
      const tag = `kaggle-${jobId}`;
      const deadline = Date.now() + 85_000;
      let release: Release | null = null;
      while (!release && Date.now() < deadline) {
        await sleep(6000);
        release = await ghJson<Release>(env, `/releases/tags/${tag}`).catch(() => null);
      }
      if (!release) return ok(JSON.stringify({ job_id: jobId, status: "running", hint: "call kaggle with only this job_id" }));
      const files = release.assets.map((asset) => asset.browser_download_url);
      // Keep releases that hold output files (the workflow removes them after a day).
      if (!files.length) {
        await gh(env, `/releases/${release.id}`, { method: "DELETE" }).catch(() => undefined);
        await gh(env, `/git/refs/tags/${tag}`, { method: "DELETE" }).catch(() => undefined);
      }
      return ok([(release.body ?? "").slice(0, 6000), ...files].join("\n"));
    } catch (error) {
      return fail(error);
    }
  });
}
