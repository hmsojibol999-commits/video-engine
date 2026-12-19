// Skills library: every skill is listed, stays short and has a clear one-line use. Reads the source text (no imports), like budget.test.ts.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const skillsSrc = readFileSync(join(root, "cloudflare", "skills.ts"), "utf8");
const digestSrc = readFileSync(join(root, "cloudflare", "skill-digests.ts"), "utf8");
const workerSrc = readFileSync(join(root, "cloudflare", "worker.ts"), "utf8");
const coreDoc = readFileSync(join(root, "cloudflare", "toolbox-doc.ts"), "utf8");

// Each entry: name, when, body (template literal).
const entries = [...skillsSrc.matchAll(/^ {2}"([a-z-]+)": \{\n {4}when: "([^"\n]+)",\n {4}body: `([\s\S]*?)`,\n {2}\},/gm)].map((m) => ({ name: m[1], when: m[2], body: m[3] }));

const SKILL_COUNT = 41; // 35 + multi-format, thumbnail-cover, accessible-video, brand-kit, series-plan (added on purpose, ideas from uploaded plugins) + timing-pass (task B3)
const BODY_MAX = 2400; // raised from 2200 on purpose (video-editing is ~2350 chars after the T27 'check a result' line; nothing was cut)
const WHEN_MAX = 140;

test("all skills are found by the test (layout kept)", () => {
  assert.equal(entries.length, SKILL_COUNT, `Found ${entries.length} skills, expected ${SKILL_COUNT}. If you add one, raise SKILL_COUNT here on purpose.`);
  const keys = [...skillsSrc.matchAll(/^ {2}"([a-z-]+)": \{$/gm)].length;
  assert.equal(keys, entries.length, "A skill entry does not match the expected layout.");
});

test("each skill stays short", () => {
  for (const e of entries) {
    assert.ok(e.body.length <= BODY_MAX, `${e.name}: body is ${e.body.length} chars, max ${BODY_MAX}. Skills cost tokens: shorten.`);
    assert.ok(e.when.length <= WHEN_MAX, `${e.name}: when is ${e.when.length} chars, max ${WHEN_MAX}.`);
    assert.ok(e.body.length > 200, `${e.name}: body looks empty.`);
    assert.ok(!e.body.includes("${"), `${e.name}: no template placeholders in a body.`);
  }
});

// Digests (H3): one per long skill, short, and the footer points to the full text. Short skills are returned whole.
const digestKeys = [...digestSrc.matchAll(/^ {2}"([a-z-]+)": \[$/gm)].map((m) => m[1]);
const DIGEST_MIN = 150;
const DIGEST_MAX = 1300;
const SHORT_BODY_MAX = 1100;

test("every digest belongs to a skill and the long skills all have one", () => {
  const names = entries.map((e) => e.name);
  for (const k of digestKeys) assert.ok(names.includes(k), `digest for unknown skill ${k}`);
  assert.equal(new Set(digestKeys).size, digestKeys.length, "duplicate digest key");
  for (const e of entries) {
    if (!digestKeys.includes(e.name)) assert.ok(e.body.length <= SHORT_BODY_MAX, `${e.name}: body is ${e.body.length} chars and has no digest. Add one in skill-digests.ts.`);
  }
});

test("digest text is short and the skill reader serves digest and full", () => {
  const lengths = [...digestSrc.matchAll(/^ {2}"([a-z-]+)": \[\n([\s\S]*?)\n {2}\],$/gm)].map((m) => ({ name: m[1], len: m[2].length }));
  assert.equal(lengths.length, digestKeys.length, "digest layout not read");
  for (const d of lengths) {
    assert.ok(d.len >= DIGEST_MIN && d.len <= DIGEST_MAX, `${d.name}: digest is ${d.len} chars, allowed ${DIGEST_MIN}-${DIGEST_MAX}.`);
  }
  assert.ok(/:full/.test(skillsSrc) && /DIGESTS/.test(skillsSrc), "skills.ts must serve :full and digests");
  assert.ok(/skill:\$\{n\}:full/.test(digestSrc), "digest footer must point to :full");
});

test("toolbox part markers exist in the guide, in order", () => {
  const parts = readFileSync(join(root, "cloudflare", "toolbox-parts.ts"), "utf8");
  const markers = [...parts.matchAll(/^ {2}\["[a-z0-9]+", "([^"]+)"\],$/gm)].map((m) => m[1]);
  assert.equal(markers.length, 10);
  const at = markers.map((m) => coreDoc.indexOf(m));
  assert.ok(at.every((p, i) => p >= 0 && (i === 0 || p > at[i - 1])), `marker positions: ${at.join(",")}`);
});

test("list_toolbox serves skills and the core doc points to them", () => {
  assert.ok(/skillsText\(topic\)/.test(workerSrc), "worker.ts must call skillsText(topic) in list_toolbox");
  assert.ok(/topic \\"skills\\"|topic "skills"/.test(coreDoc), "core doc must mention the skills topic");
});

test("skill types: the index filters by type and the core list is declared", () => {
  assert.ok(skillsSrc.includes("const CORE = new Set"), "skills.ts must declare the core skills");
  assert.ok(skillsSrc.includes("skillType(name) === type"), "index must filter by type");
  for (const n of ["think-first", "agent-efficiency", "weak-points-guard", "debug-verify", "mcp-tools"]) assert.ok(entries.some((e) => e.name === n), "core skill missing: " + n);
});

test("file skills: list_toolbox reads skills/<type>/*.md from GitHub, built-in wins, fails soft, names are checked", () => {
  const fileSrc = readFileSync(join(root, "cloudflare", "file-skills.ts"), "utf8");
  assert.ok(/fileSkillsText\(env, topic, builtin\)/.test(workerSrc), "worker.ts must call fileSkillsText in list_toolbox");
  assert.ok(fileSrc.includes("const NAME_RE") && fileSrc.includes("NAME_RE.test(name)"), "names must be checked before they go into a path");
  assert.ok(fileSrc.includes("hasOwnProperty.call(SKILLS, name)"), "built-in skills must win over files");
  assert.ok(/catch \{ return undefined; \}/.test(fileSrc), "must fail soft");
});
