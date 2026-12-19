/* FX motion parts as pure functions of t (seek-pure). Load after toolbox: <script src="lib/fx-motion.js"></script>.
   c = a container div with position:absolute/relative; coordinates are px inside it. Each call updates (and first time creates) its own layer, keyed by o.id.
   FX.arrow(c,t,{from:[x,y],to:[x,y],bend:0,at,dur:.7,color,width:8,id}) line draws from -> to, then the head pops. bend = px the middle bows sideways. Returns 0..1.
   FX.callout(c,t,{x,y,tx,ty,text,at,dur:.8,color,bg,fg,size:40,id}) dot pops at (x,y), leader line draws to (tx,ty), label springs in there. Returns 0..1.
   FX.timeline(c,t,{items:['2019','2020'],x,y,len:800,dir:'h'|'v',at,dur:2,color,width:8,size:34,id}) line draws, a node and label pops as it passes each one. Returns 0..1. */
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
    c._fxm = c._fxm || {};
    if (!c._fxm[key]) c._fxm[key] = build();
    return c._fxm[key];
  };
  function layer(c) {
    const s = svgEl("svg", { width: "100%", height: "100%" });
    s.style.cssText = "position:absolute;left:0;top:0;width:100%;height:100%;overflow:visible;pointer-events:none";
    c.appendChild(s);
    return s;
  }
  function label(c, size, color, bg, fg) {
    const d = document.createElement("div");
    d.style.cssText = `position:absolute;white-space:nowrap;font:800 ${size}px Inter,sans-serif;color:${fg};background:${bg};border:4px solid ${color};border-radius:18px;padding:12px 26px;pointer-events:none`;
    c.appendChild(d);
    return d;
  }
  function arrow(c, t, o = {}) {
    const from = o.from || [100, 100], to = o.to || [500, 100], at = num(o.at, 0), dur = num(o.dur, 0.7), w = num(o.width, 8), bend = num(o.bend, 0), color = o.color || "#ffd166";
    const m = box(c, "arrow:" + (o.id || "a"), () => {
      const s = layer(c);
      const line = svgEl("path", { fill: "none", "stroke-linecap": "round", pathLength: "1" });
      const head = svgEl("path", { fill: "none", "stroke-linecap": "round", "stroke-linejoin": "round" });
      s.appendChild(line); s.appendChild(head);
      return { line, head };
    });
    const [x1, y1] = from, [x2, y2] = to, dx = x2 - x1, dy = y2 - y1, len = Math.hypot(dx, dy) || 1;
    const cx = (x1 + x2) / 2 - (dy / len) * bend, cy = (y1 + y2) / 2 + (dx / len) * bend;
    const k = prog(t, at, dur, "inOut");
    m.line.setAttribute("d", `M${x1} ${y1} Q${cx} ${cy} ${x2} ${y2}`);
    m.line.setAttribute("stroke", color); m.line.setAttribute("stroke-width", w);
    m.line.style.strokeDasharray = "1"; m.line.style.strokeDashoffset = String(1 - k);
    m.line.style.opacity = k > 0 ? 1 : 0;
    const a = Math.atan2(y2 - cy, x2 - cx), hs = w * 3, h = clamp((k - 0.85) / 0.15);
    const p1 = [x2 - hs * Math.cos(a - 0.5), y2 - hs * Math.sin(a - 0.5)], p2 = [x2 - hs * Math.cos(a + 0.5), y2 - hs * Math.sin(a + 0.5)];
    m.head.setAttribute("d", `M${p1[0]} ${p1[1]} L${x2} ${y2} L${p2[0]} ${p2[1]}`);
    m.head.setAttribute("stroke", color); m.head.setAttribute("stroke-width", w);
    m.head.style.opacity = h;
    return k;
  }
  function callout(c, t, o = {}) {
    const x = num(o.x, 200), y = num(o.y, 200), tx = num(o.tx, x + 250), ty = num(o.ty, y - 150), at = num(o.at, 0), dur = num(o.dur, 0.8);
    const color = o.color || "#ffd166", size = num(o.size, 40);
    const m = box(c, "callout:" + (o.id || "c"), () => {
      const s = layer(c);
      const line = svgEl("line", { "stroke-width": 6, "stroke-linecap": "round" });
      const dot = svgEl("circle", {});
      s.appendChild(line); s.appendChild(dot);
      return { line, dot, lab: label(c, size, color, o.bg || "#1d2140", o.fg || "#fff") };
    });
    const d = prog(t, at, 0.3, "back"), l = prog(t, at + 0.2, dur * 0.6, "out"), s = prog(t, at + 0.2 + dur * 0.5, 0.4, "back");
    m.dot.setAttribute("cx", x); m.dot.setAttribute("cy", y); m.dot.setAttribute("r", 14 * d); m.dot.setAttribute("fill", color);
    m.line.setAttribute("x1", x); m.line.setAttribute("y1", y);
    m.line.setAttribute("x2", x + (tx - x) * l); m.line.setAttribute("y2", y + (ty - y) * l);
    m.line.setAttribute("stroke", color);
    m.line.style.opacity = l > 0 ? 1 : 0;
    if (m.lab.textContent !== (o.text || "")) m.lab.textContent = o.text || "";
    m.lab.style.left = tx + "px"; m.lab.style.top = ty + "px";
    m.lab.style.transform = `translate(-50%,-50%) scale(${Math.max(0, s)})`;
    m.lab.style.opacity = clamp(s * 1.5);
    return clamp((t - at) / (0.2 + dur * 0.5 + 0.4));
  }
  function timeline(c, t, o = {}) {
    const items = Array.isArray(o.items) && o.items.length ? o.items.map(String) : ["1", "2", "3"];
    const x = num(o.x, 140), y = num(o.y, 900), len = num(o.len, 800), vert = o.dir === "v", at = num(o.at, 0), dur = num(o.dur, 2), w = num(o.width, 8), size = num(o.size, 34), color = o.color || "#ffd166";
    const n = items.length;
    const m = box(c, "timeline:" + (o.id || "t"), () => {
      const s = layer(c);
      const base = svgEl("line", { "stroke-width": w, "stroke-linecap": "round", stroke: "rgba(255,255,255,.18)" });
      const line = svgEl("line", { "stroke-width": w, "stroke-linecap": "round", stroke: color });
      s.appendChild(base); s.appendChild(line);
      const nodes = items.map((txt) => {
        const dot = svgEl("circle", { fill: color });
        s.appendChild(dot);
        const lab = document.createElement("div");
        lab.style.cssText = `position:absolute;white-space:nowrap;font:800 ${size}px Inter,sans-serif;color:#fff;pointer-events:none`;
        lab.textContent = txt;
        c.appendChild(lab);
        return { dot, lab };
      });
      return { base, line, nodes };
    });
    const k = prog(t, at, dur, "inOut");
    const ex = vert ? x : x + len, ey = vert ? y + len : y;
    m.base.setAttribute("x1", x); m.base.setAttribute("y1", y); m.base.setAttribute("x2", ex); m.base.setAttribute("y2", ey);
    m.line.setAttribute("x1", x); m.line.setAttribute("y1", y);
    m.line.setAttribute("x2", x + (ex - x) * k); m.line.setAttribute("y2", y + (ey - y) * k);
    m.nodes.forEach((nd, i) => {
      const f = n === 1 ? 0 : i / (n - 1);
      const nx = vert ? x : x + len * f, ny = vert ? y + len * f : y;
      const s = prog(t, at + dur * f, 0.35, "back");
      nd.dot.setAttribute("cx", nx); nd.dot.setAttribute("cy", ny); nd.dot.setAttribute("r", (w * 1.8) * Math.max(0, s));
      const alt = i % 2 === 1;
      nd.lab.style.left = (vert ? nx + (alt ? -50 : 50) : nx) + "px";
      nd.lab.style.top = (vert ? ny : ny + (alt ? 56 : -56)) + "px";
      nd.lab.style.transform = `translate(${vert ? (alt ? "-100%" : "0") : "-50%"},-50%) scale(${Math.max(0, s)})`;
      nd.lab.style.opacity = clamp(s * 1.5);
    });
    return k;
  }
  FX.arrow = arrow;
  FX.callout = callout;
  FX.timeline = timeline;
})();
