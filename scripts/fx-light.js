/* FX light parts as pure functions of t (seek-pure). Load after toolbox: <script src="lib/fx-light.js"></script>.
   c = a canvas from FX.canvas(z) (own canvas per effect: each call clears it, like FX.rays and FX.flare).
   FX.sparkle(c,t,{at,end,x,y,w,h,count:24,size:26,color:'255,240,200',speed:1.4,seed:1}) twinkling four-point stars at fixed seeded spots inside the box (default whole canvas); fades in/out at at/end.
   FX.flash(c,t,{at,dur:.35,color:'255,255,255',peak:.9,x,y}) impact flash: full-canvas colour (radial from x,y when given) that hits at once and fades fast. Returns 0..1 strength.
   Already in toolbox.js: bokeh = FX.background style 'bokeh'; FX.vignette, FX.grain, FX.rays, FX.flare, FX.rain, FX.lightning. */
(function () {
  const FX = (window.FX = window.FX || {});
  const clamp = (x) => Math.min(1, Math.max(0, x));
  const num = (v, d) => (v == null || Number.isNaN(Number(v)) ? d : Number(v));
  const rand = (n) => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };
  function sparkle(c, t, o = {}) {
    const g = c.getContext("2d");
    g.clearRect(0, 0, c.width, c.height);
    const at = num(o.at, 0), end = o.end == null ? Infinity : num(o.end, Infinity);
    if (t < at || t >= end) return 0;
    const x = num(o.x, 0), y = num(o.y, 0), w = num(o.w, c.width), h = num(o.h, c.height), n = Math.max(1, Math.round(num(o.count, 24)));
    const size = num(o.size, 26), speed = num(o.speed, 1.4), seed = num(o.seed, 1), col = o.color || "255,240,200";
    const k = clamp((t - at) / 0.4) * (end === Infinity ? 1 : clamp((end - t) / 0.4));
    g.globalCompositeOperation = "lighter";
    for (let i = 0; i < n; i++) {
      const r = seed * 100 + i * 7;
      const px = x + rand(r + 1) * w, py = y + rand(r + 2) * h, ph = rand(r + 3) * 6.283, sp = speed * (0.6 + rand(r + 4) * 0.8);
      const tw = Math.max(0, Math.sin((t - at) * sp * 2 + ph)); // 0..1 twinkle
      const s = size * (0.35 + rand(r + 5) * 0.65) * tw * k;
      if (s < 0.5) continue;
      g.fillStyle = `rgba(${col},${0.9 * tw * k})`;
      g.beginPath();
      g.moveTo(px, py - s); g.quadraticCurveTo(px, py, px + s, py);
      g.quadraticCurveTo(px, py, px, py + s); g.quadraticCurveTo(px, py, px - s, py);
      g.quadraticCurveTo(px, py, px, py - s); g.closePath(); g.fill();
    }
    g.globalCompositeOperation = "source-over";
    return k;
  }
  function flash(c, t, o = {}) {
    const g = c.getContext("2d");
    g.clearRect(0, 0, c.width, c.height);
    const at = num(o.at, 0), dur = num(o.dur, 0.35), peak = num(o.peak, 0.9), col = o.color || "255,255,255";
    if (t < at || t >= at + dur || dur <= 0) return 0;
    const k = Math.pow(1 - clamp((t - at) / dur), 2) * peak;
    if (o.x != null && o.y != null) {
      const r = Math.hypot(c.width, c.height);
      const gr = g.createRadialGradient(num(o.x, 0), num(o.y, 0), 0, num(o.x, 0), num(o.y, 0), r);
      gr.addColorStop(0, `rgba(${col},${k})`); gr.addColorStop(1, `rgba(${col},${k * 0.25})`);
      g.fillStyle = gr;
    } else g.fillStyle = `rgba(${col},${k})`;
    g.fillRect(0, 0, c.width, c.height);
    return k;
  }
  FX.sparkle = sparkle;
  FX.flash = flash;
})();
