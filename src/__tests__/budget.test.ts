// Token budget: the tool definitions are sent to Claude in every chat, so they must stay small.
// These checks read the Worker source (no imports) and fail CI if the tool text grows too much.
import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { dirname, join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

// dist/__tests__/budget.test.js -> repo root is two levels up
const root = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const cfDir = join(root, "cloudflare");
const sources = readdirSync(cfDir).filter((f) => f.endsWith(".ts")).map((f) => ({ file: f, text: readFileSync(join(cfDir, f), "utf8") }));
const src = (f: string) => sources.find((s) => s.file === f)?.text ?? "";

// Everything the model sees per tool: name, description and input schema (source text up to the handler).
function toolTextSize(): number {
  let total = 0;
  for (const { text } of sources) {
    for (const m of text.matchAll(/server\.registerTool\("[a-z_]+",\s*\{/g)) {
      const start = m.index ?? 0;
      const end = text.indexOf("}, async", start);
      total += (end > start ? end : start + 1500) - start;
    }
  }
  const shape = src("htmlspec.ts").match(/export const HtmlSpecShape = \{[\s\S]*?\n\};/);
  return total + (shape ? shape[0].length : 0);
}

// Raise these only on purpose, and only after trying to make the new tool smaller.
// 19_500 since 2026-12-13: room for the screenshot and find_asset tools.
// 20_000 since 2026-12-14: the edit_media tool (video-editor-engine), already shortened; its usage lives in skill:video-editing.
// 20_400 since 2026-12-17: the read-only gh_releases tool (Sajib asked), already shortened; usage is in cloudflare/release-tool.ts.
// 20_800 since 2026-12-19: optional repo arg on repo_*, actions and ship, so one connector works on every repo of the owner (Sajib asked).
const TOOL_TEXT_BUDGET = 20_800;
// 3_700 since 2026-12-13: the first-steps rule that points new agents to RULES.md.
// 3_900 since 2026-12-13: the analyze_media-before-delivery rule (audio-video-analysis task 9).
const INSTRUCTIONS_BUDGET = 3_900;

test("tool definitions stay within the token budget", () => {
  const size = toolTextSize();
  assert.ok(size <= TOOL_TEXT_BUDGET, `Tool text is ${size} chars, budget ${TOOL_TEXT_BUDGET}. Shorten descriptions or move detail into list_toolbox.`);
});

test("server instructions stay short", () => {
  const m = src("project-tools.ts").match(/INSTRUCTIONS = \[([\s\S]*?)\]\.join/);
  assert.ok(m, "INSTRUCTIONS not found");
  assert.ok(m[1].length <= INSTRUCTIONS_BUDGET, `INSTRUCTIONS is ${m[1].length} chars, budget ${INSTRUCTIONS_BUDGET}.`);
});

test("AGENT_CARD.md stays small (project_resume shows it)", () => {
  const card = readFileSync(join(root, "AGENT_CARD.md"), "utf8").trim();
  assert.ok(card.length <= 2600 && card.split("\n").length <= 40, `AGENT_CARD.md is ${card.length} chars`);
});

test("no long lists as enums in tool schemas (every value is sent in every chat)", () => {
  for (const { file, text } of sources) {
    assert.ok(!/z\.enum\(\s*[A-Za-z_]/.test(text), `${file}: z.enum(<named list>) is not allowed; validate on the server instead.`);
    for (const m of text.matchAll(/z\.enum\(\s*\[([^\]]*)\]/g)) {
      const n = m[1].split(",").filter((x) => x.trim()).length;
      assert.ok(n <= 12, `${file}: z.enum with ${n} values; keep enums to 12 or fewer.`);
    }
  }
});

test("every sound name is documented in list_toolbox", () => {
  const block = src("htmlspec.ts").match(/SFX_NAMES = \[([\s\S]*?)\] as const/);
  assert.ok(block, "SFX_NAMES not found");
  const names = [...block[1].matchAll(/"([a-z_]+)"/g)].map((m) => m[1]);
  assert.ok(names.length > 50, "SFX_NAMES looks empty");
  const doc = src("toolbox-doc.ts");
  const missing = names.filter((n) => !new RegExp(`(?<![a-z_])${n}(?![a-z_])`).test(doc));
  assert.deepEqual(missing, [], `Sound names missing from toolbox-doc.ts: ${missing.join(", ")}`);
});
