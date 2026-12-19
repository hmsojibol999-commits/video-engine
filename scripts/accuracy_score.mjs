// Task 8: score the run of accuracy_run.py against the known faults. Usage: node scripts/accuracy_score.mjs <workdir>
import { readFileSync } from "node:fs";
import { compareToScript, crossCheck } from "../dist/compare.js";

const work = process.argv[2];
const read = (p) => JSON.parse(readFileSync(`${work}/${p}`, "utf8"));
const answers = read("fx/answers.json");
const MEASURE = { silence: "long_silence", clipping: "clipping", black: "black", frozen: "frozen" };
const near = (a, b) => Math.abs(a - b) <= 0.5;

// does this finding explain this known fault?
const explains = (fault, found) => {
  if (fault.type in MEASURE) return found.kind === MEASURE[fault.type] && found.start < fault.end && found.end > fault.start;
  if (!found.diff) return false;
  const d = found.diff;
  if (fault.type === "missing_word") return d.type === "missing" && d.scriptWord === fault.script_word;
  if (fault.type === "cut_word") return d.type !== "extra" && d.scriptWord === fault.script_word;
  if (fault.type === "extra_word") return d.type === "extra" && d.heardWord === fault.heard_word && near(d.at, fault.start);
  return d.type === "changed" && d.scriptWord === fault.script_word;
};

let total = 0, caught = 0, unsureOnly = 0, falseAlarms = 0, unsureNoise = 0;
for (const [name, info] of Object.entries(answers.files)) {
  const report = read(`${name}/report.json`);
  const diffs = crossCheck(compareToScript(answers.script, read(`${name}/transcript.json`).words).diffs, read(`${name}/second.json`).words);
  const found = [
    ...report.findings.filter((f) => f.kind !== "level").map((f) => ({ ...f, label: f.text, unsure: false })),
    ...diffs.map((d) => ({ diff: d, unsure: d.unsure, label: `${d.type} ${d.scriptWord ?? "-"}/${d.heardWord ?? "-"} @${d.at}` })),
  ];
  const used = new Set();
  const lines = [];
  for (const fault of info.faults) {
    total++;
    const hits = found.filter((f) => explains(fault, f));
    hits.forEach((h) => used.add(h));
    const label = `${fault.type} ${fault.script_word ?? fault.heard_word ?? ""}`.trim();
    if (hits.some((h) => !h.unsure)) { caught++; lines.push(`  CAUGHT ${label}`); }
    else if (hits.length) { unsureOnly++; lines.push(`  UNSURE ${label}`); }
    else lines.push(`  MISSED ${label}`);
  }
  for (const f of found.filter((x) => !used.has(x))) {
    if (f.unsure) { unsureNoise++; lines.push(`  unsure (no fault there): ${f.label}`); }
    else { falseAlarms++; lines.push(`  FALSE ALARM: ${f.label}`); }
  }
  console.log(`${name}\n${lines.join("\n") || "  clean: nothing reported"}`);
}
console.log(`\nTOTAL faults ${total}: caught ${caught}, only unsure ${unsureOnly}, missed ${total - caught - unsureOnly}; false alarms ${falseAlarms}; unsure with no fault ${unsureNoise}`);
