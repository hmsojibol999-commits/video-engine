/* FX.text3d: extruded 3D text from stacked text layers in CSS 3D (no WebGL). Pure function of t (seek-pure). Load after toolbox: <script src="lib/fx-text3d.js"></script>.
   FX.text3d(host,t,{text,at:0,dur:1.2,from:-80,to:0,sway:10,period:4,tilt:8,depth:40,layers:24,size:200,weight:900,font:'Inter, sans-serif',color:'#fff',side:auto,perspective:1400}) host = an absolute box (set left/top/width/height; it is centred inside). Needs text (the host's own content is replaced). It turns from 'from' to 'to' degrees (rotateY) with an ease-out and grows in, then sways +-sway degrees every period seconds. depth = thickness in px, layers = stack count (2-60, more = smoother edge). side = colour of the edge layers (default: a darker colour made from color when it is a #hex).
   Pin HTML or other text next to it as usual. For real 3D objects (box, sphere, torus, extrude) with lights and an orbit camera use FX.d3. Returns 0..1 (the turn-in progress). FX.text3d.state(t,opts) gives the numbers only.
   Limits: flat letters stacked, so a very sharp side-on angle (|rotY| above 75) shows thin lines between layers. Looks not verified by eye until a preview is seen. */
(function () {
  const FX = (window.FX = window.FX || {});
  const clamp = (x) => Math.min(1, Math.max(0, x));
  const num = (v, d) => (v == null || Number.isNaN(Number(v)) ? d : Number(v));
  const easeOut = (x) => 1 - Math.pow(1 - x, 3);
  function state(t, o = {}) {
    const at = num(o.at, 0), dur = num(o.dur, 1.2);
    const k = dur <= 0 ? (t >= at ? 1 : 0) : clamp((t - at) / dur), e = easeOut(k);
    const from = num(o.from, -80), to = num(o.to, 0), sway = num(o.sway, 10), period = Math.max(0.1, num(o.period, 4));
    const after = Math.max(0, t - at - dur);
    const rotY = from + (to - from) * e + (k >= 1 ? sway * Math.sin((2 * Math.PI * after) / period) * clamp(after / 0.8) : 0);
    return { k, opacity: clamp(k * 3), rotY, rotX: num(o.tilt, 8) * (0.4 + 0.6 * e), scale: 0.6 + 0.4 * e };
  }
  function darker(c) {
    const m = /^#([0-9a-f]{6})$/i.exec(String(c));
    if (!m) return "#333";
    const v = parseInt(m[1], 16), f = (s) => Math.round(((v >> s) & 255) * 0.45).toString(16).padStart(2, "0");
    return "#" + f(16) + f(8) + f(0);
  }
  function build(host, o, text) {
    const layers = Math.max(2, Math.min(60, Math.round(num(o.layers, 24)))), depth = num(o.depth, 40);
    const color = o.color || "#fff", side = o.side || darker(color);
    host.textContent = "";
    host.style.display = "grid";
    host.style.placeItems = "center";
    host.style.perspective = num(o.perspective, 1400) + "px";
    const inner = document.createElement("div");
    inner.style.display = "grid";
    inner.style.placeItems = "center";
    inner.style.transformStyle = "preserve-3d";
    for (let i = 0; i < layers; i++) {
      const s = document.createElement("div");
      const z = -depth / 2 + (depth * i) / (layers - 1);
      s.textContent = text;
      s.style.gridArea = "1 / 1";
      s.style.whiteSpace = "nowrap";
      s.style.textAlign = "center";
      s.style.fontSize = num(o.size, 200) + "px";
      s.style.fontWeight = String(num(o.weight, 900));
      s.style.fontFamily = o.font || "Inter, sans-serif";
      s.style.color = i === layers - 1 ? color : side;
      s.style.transform = `translateZ(${z.toFixed(2)}px)`;
      inner.appendChild(s);
    }
    host.appendChild(inner);
    return { inner, layers };
  }
  function text3d(host, t, o = {}) {
    const text = String(o.text == null ? "" : o.text);
    const key = [text, o.layers, o.depth, o.color, o.side, o.size, o.weight, o.font, o.perspective].join("|");
    if (!host._t3d || host._t3d.key !== key) { host._t3d = build(host, o, text); host._t3d.key = key; }
    const s = state(t, o);
    host.style.opacity = s.opacity;
    host._t3d.inner.style.transform = `rotateX(${s.rotX.toFixed(2)}deg) rotateY(${s.rotY.toFixed(2)}deg) scale(${s.scale.toFixed(3)})`;
    return s.k;
  }
  text3d.state = state;
  FX.text3d = text3d;
})();
