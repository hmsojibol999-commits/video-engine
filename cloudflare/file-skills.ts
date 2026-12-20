// File skills: skills/<type>/<name>.md in the engine repo, read from GitHub (default ref) when list_toolbox asks for them.
// Built-in skills (skills.ts) always win. Any error returns undefined, so list_toolbox still serves the built-in text.
import { ghJson, defRef, type RepoEnv } from "./repo-tools.js";
import { SKILLS, skillType } from "./skills.js";

const NAME_RE = /^[a-z0-9][a-z0-9_-]{0,59}$/i; // checked before a name goes into a GitHub path
const MAX_TEXT = 6000;

type Entry = { name: string; type: string };

function b64dec(text: string): string {
  const bin = atob(text.replace(/\s/g, ""));
  return new TextDecoder().decode(Uint8Array.from(bin, (c) => c.charCodeAt(0)));
}

async function readDir(env: RepoEnv, path: string): Promise<Entry[]> {
  const list = await ghJson<Entry[]>(env, `/contents/${path}?ref=${encodeURIComponent(defRef(env))}`);
  return Array.isArray(list) ? list : [];
}

async function readFile(env: RepoEnv, path: string): Promise<string | undefined> {
  try {
    const f = await ghJson<{ content?: string }>(env, `/contents/${path}?ref=${encodeURIComponent(defRef(env))}`);
    return typeof f?.content === "string" ? b64dec(f.content) : undefined;
  } catch { return undefined; }
}

async function fileTypes(env: RepoEnv): Promise<string[]> {
  return (await readDir(env, "skills")).filter((e) => e.type === "dir" && NAME_RE.test(e.name)).map((e) => e.name);
}

// One line for the index: the 'Use when:' line, else the first line that is not a heading.
export function whenLine(text: string): string {
  const lines = text.split("\n").map((l) => l.trim()).filter(Boolean);
  const use = lines.find((l) => l.startsWith("Use when:"));
  return (use ?? lines.find((l) => !l.startsWith("#")) ?? "").replace(/^Use when:\s*/, "").slice(0, 120);
}

export async function fileSkillsText(env: RepoEnv, topic: string | undefined, builtin: string | undefined): Promise<string | undefined> {
  if (typeof topic !== "string") return undefined;
  try {
    if (topic === "skills") {
      const types = (await fileTypes(env)).filter((t) => !Object.keys(SKILLS).some((n) => skillType(n) === t));
      return types.length && builtin ? `${builtin}\nFile skills (GitHub, skills/<type>/): ${types.join(", ")}. List one with list_toolbox topic "skills:<type>".` : undefined;
    }
    if (topic.startsWith("skills:")) {
      const t = topic.slice(7).trim();
      if (!NAME_RE.test(t) || Object.keys(SKILLS).some((n) => skillType(n) === t)) return undefined;
      const files = (await readDir(env, `skills/${t}`)).filter((e) => e.type === "file" && e.name.endsWith(".md") && NAME_RE.test(e.name.slice(0, -3))).slice(0, 20);
      if (!files.length) return undefined;
      const lines = await Promise.all(files.map(async (f) => {
        const text = await readFile(env, `skills/${t}/${f.name}`);
        return `- ${f.name.slice(0, -3)}: ${text ? whenLine(text) : "(unreadable)"}`;
      }));
      return `SKILLS of type "${t}" (files in GitHub; read one with list_toolbox topic "skill:<name>"):\n${lines.join("\n")}`;
    }
    if (topic.startsWith("skill:")) {
      let name = topic.slice(6).trim();
      if (name.endsWith(":full")) name = name.slice(0, -5).trim();
      if (!NAME_RE.test(name) || Object.prototype.hasOwnProperty.call(SKILLS, name)) return undefined;
      const found = await Promise.all((await fileTypes(env)).map((t) => readFile(env, `skills/${t}/${name}.md`)));
      const text = found.find((x) => typeof x === "string");
      return text ? text.slice(0, MAX_TEXT) : undefined;
    }
  } catch { return undefined; }
  return undefined;
}
