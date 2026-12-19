/* FX diagram parts as pure functions of t (seek-pure). Load after toolbox: <script src="lib/fx-diagram.js"></script>.
   c = a container div with position:absolute/relative; coordinates are px inside it. Each call builds its layer once, keyed by o.id.
   FX.flow(c,t,{steps:['Idea','Draft','Ship'],x,y,w:260,h:130,gap:90,dir:'h'|'v',at,per:.6,color,bg,fg,size:36,id}) boxes pop one by one, an arrow draws between them. (x,y) = top-left of the first box. Returns 0..1.
   FX.compare(c,t,{left:{title,items:[]},right:{title,items:[]},x,y,w:440,gap:60,at,per:.5,colors:[a,b],size:34,id}) two columns: titles pop, then rows slide in side by side, VS badge between. Returns 0..1.
   Charts: use FX.lineChart / FX.pie / FX.donut / FX.barRace / FX.progressRing from toolbox.js. */
(function () {
  const FX = (window.FX = window.FX || {});
  const NS = "http://www.w3.org/2000/svg";
  const clamp = (x) => Math.min(1, Math.max(0, x));
  const EASE = {
    out: (x) => 1 - Math.pow(1 - x, 3),
    inOut: (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2),
    back: (x) => 1 + 2.7 * Math.pow(x - 1, 3) + 1.7 * Math.pow(x - 1, 2),
  };
  const prog = (t, at, dur, kind) => { const k = dur <= 0 ? (t >= at ? 1 : 0) : clamp((t - at) / dur); return k <= 0 ? 0 : k >= 1 ? 1 : (EASE[kind || "out"] || EASE.out)(k); };
  const num = (v, d) => (v == null || Number.isNaN(Number(v)) ? d : Number(v));
  const svgEl = (tag, attrs) => { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); return e; };
  const box = (c, key, build) => {
    c._fxd = c._fxd || {};
    if (!c._fxd[key]) c._fxd[key] = build();
    return c._fxd[key];
  };
  function cell(c, css) {
    const d = document.createElement("div");
    d.style.cssText = "position:absolute;box-sizing:border-box;pointer-events:none;display:flex;align-items:center;justify-content:center;text-align:center;" + css;
    c.appendChild(d);
    return d;
  }
  function flow(c, t, o = {}) {
    const steps = Array.isArray(o.steps) && o.steps.length ? o.steps.map(String) : ["1", "2", "3"];
    const x = num(o.x, 90), y = num(o.y, 700), w = num(o.w, 260), h = num(o.h, 130), gap = num(o.gap, 90), at = num(o.at, 0), per = num(o.per, 0.6), size = num(o.size, 36);
    const vert = o.dir === "v", color = o.color || "#ffd166", n = steps.length;
    const m = box(c, "flow:" + (o.id || "f"), () => {
      const s = svgEl("svg", { width: "100%", height: "100%" });
      s.style.cssText = "position:absolute;left:0;top:0;width:100%;height:100%;overflow:visible;pointer-events:none";
      c.appendChild(s);
      const boxes = steps.map((txt) => {
        const d = cell(c, `width:${w}px;height:${h}px;font:800 ${size}px Inter,sans-serif;color:${o.fg || "#fff"};background:${o.bg || "#1d2140"};border:5px solid ${color};border-radius:22px;padding:8px 14px`);
        d.textContent = txt;
        return d;
      });
      const links = steps.slice(1).map(() => {
        const line = svgEl("line", { stroke: color, "stroke-width": 8, "stroke-linecap": "round", pathLength: "1" });
        const head = svgEl("path", { fill: "none", stroke: color, "stroke-width": 8, "stroke-linecap": "round", "stroke-linejoin": "round" });
        s.appendChild(line); s.appendChild(head);
        return { line, head };
      });
      return { boxes, links };
    });
    const stepW = vert ? h + gap : w + gap;
    m.boxes.forEach((d, i) => {
      const bx = vert ? x : x + i * stepW, by = vert ? y + i * stepW : y;
      const s = prog(t, at + i * per, 0.4, "back");
      d.style.left = bx + "px"; d.style.top = by + "px";
      d.style.transform = `scale(${Math.max(0, s)})`;
      d.style.opacity = clamp(s * 1.5);
    });
    m.links.forEach((l, i) => {
      const ax = vert ? x + w / 2 : x + i * stepW + w + 12, ay = vert ? y + i * stepW + h + 12 : y + h / 2;
      const bx = vert ? ax : x + (i + 1) * stepW - 12, by = vert ? y + (i + 1) * stepW - 12 : ay;
      const k = prog(t, at + i * per + 0.35, per * 0.6, "inOut");
      l.line.setAttribute("x1", ax); l.line.setAttribute("y1", ay);
      l.line.setAttribute("x2", ax + (bx - ax) * k); l.line.setAttribute("y2", ay + (by - ay) * k);
      l.line.style.opacity = k > 0 ? 1 : 0;
      const hs = 22, hd = k >= 1 ? 1 : clamp((k - 0.8) / 0.2);
      l.head.setAttribute("d", vert ? `M${bx - hs} ${by - hs} L${bx} ${by} L${bx + hs} ${by - hs}` : `M${bx - hs} ${by - hs} L${bx} ${by} L${bx - hs} ${by + hs}`);
      l.head.style.opacity = hd;
    });
    return clamp((t - at) / (per * (n - 1) + 0.4 + per * 0.6 + 0.0001));
  }
  function compare(c, t, o = {}) {
    const L = o.left || { title: "A", items: [] }, R = o.right || { title: "B", items: [] };
    const x = num(o.x, 80), y = num(o.y, 500), w = num(o.w, 440), gap = num(o.gap, 60), at = num(o.at, 0), per = num(o.per, 0.5), size = num(o.size, 34);
    const cols = o.colors || ["#5ee0c1", "#ff5e62"], rows = Math.max((L.items || []).length, (R.items || []).length);
    const m = box(c, "compare:" + (o.id || "v"), () => {
      const mk = (side, col) => {
        const title = cell(c, `width:${w}px;height:110px;font:900 ${size + 8}px Inter,sans-serif;color:#14172b;background:${col};border-radius:22px`);
        title.textContent = side.title || "";
        const items = (side.items || []).map((txt) => {
          const d = cell(c, `width:${w}px;height:96px;font:700 ${size}px Inter,sans-serif;color:#fff;background:#1d2140;border:4px solid ${col};border-radius:18px;padding:6px 14px`);
          d.textContent = String(txt);
          return d;
        });
        return { title, items };
      };
      const vs = cell(c, "width:84px;height:84px;font:900 32px Inter,sans-serif;color:#14172b;background:#ffd166;border-radius:50%");
      vs.textContent = "VS";
      return { a: mk(L, cols[0]), b: mk(R, cols[1]), vs };
    });
    const lx = x, rx = x + w + gap;
    const place = (side, px, dir) => {
      const ts = prog(t, at, 0.4, "back");
      side.title.style.left = px + "px"; side.title.style.top = y + "px";
      side.title.style.transform = `scale(${Math.max(0, ts)})`; side.title.style.opacity = clamp(ts * 1.5);
      side.items.forEach((d, i) => {
        const k = prog(t, at + 0.5 + i * per, 0.45, "out");
        d.style.left = px + "px"; d.style.top = (y + 140 + i * 116) + "px";
        d.style.transform = `translateX(${(1 - k) * 120 * dir}px)`; d.style.opacity = k;
      });
    };
    place(m.a, lx, -1); place(m.b, rx, 1);
    const vk = prog(t, at + 0.2, 0.4, "back");
    m.vs.style.left = (x + w + gap / 2 - 42) + "px"; m.vs.style.top = (y + 13) + "px";
    m.vs.style.transform = `scale(${Math.max(0, vk)})`;
    return clamp((t - at) / (0.5 + Math.max(0, rows - 1) * per + 0.45));
  }
  FX.flow = flow;
  FX.compare = compare;
})();
