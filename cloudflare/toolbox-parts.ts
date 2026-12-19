// Splits TOOLBOX_DOC (kept as one string) into parts, so list_toolbox does not send everything every time.
// Each cut starts a segment at its marker; segments with the same name are joined. Default = core + rules + index.
const CUTS: Array<[part: string, marker: string]> = [
  ["core", "HTML page contract"],
  ["api", "FX.p(t,at,dur,ease)"],
  ["sounds", "FX.sfx(at,name,volume)"],
  ["core", "GSAP: build"],
  ["images", "Images: call"],
  ["rules", "Layout: fill"],
  ["design", "DESIGN (read"],
  ["motion", "MOTION MODE"],
  ["sounds", "MOOD MUSIC"],
  ["v4", "ENGINE V4"],
];

const INDEX = `PARTS (list_toolbox topic "<name>"). Read before writing a video: api, sounds; then only what the video needs.
api: FX helpers, captions, charts, icons. sounds: sfx names, sound design, mood music. images: make_image pictures.
design: look, layout, preview workflow. motion: motion graphics without narration. v4: camera, particles, text, diagrams, 3D.
Also: libs, skills, all (the full guide).`;

export function toolboxText(doc: string, topic?: string): string {
  if (topic === "all") return doc;
  const starts = CUTS.map(([part, marker]) => ({ part, at: doc.indexOf(marker) }));
  // A lost marker must not hide text: fall back to the full guide.
  if (starts.some((s, i) => s.at < 0 || (i > 0 && s.at <= starts[i - 1].at))) return doc;
  const part = (name: string) =>
    starts.map((s, i) => (s.part === name ? doc.slice(i ? s.at : 0, starts[i + 1]?.at ?? doc.length).trim() : "")).filter(Boolean).join("\n\n");
  if (topic && starts.some((s) => s.part === topic) && topic !== "core" && topic !== "rules") return part(topic);
  return `${part("core")}\n\n${part("rules")}\n\n${INDEX}`;
}
