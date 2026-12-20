/* FX.cam: one camera as a pure function of t (seek-pure, no random calls). Load after toolbox: <script src="lib/fx-camera.js"></script>.
   FX.cam(target, t, opts). target = ONE element (a wrapper that holds the whole scene) or an ARRAY of layer wrappers, back to front (depth parallax).
   Do not use FX.camera/push/quake/shake/parallax on the same element: all of them write style.transform.
   opts:
     moments: [{at, dur=2, to=1.2, x=50, y=50, kind='inOut', hold=true, stay=0, back=dur}]  push-in (or pull-out, to < 1) toward a point (x,y in % of the box).
       Moments run in time order. hold=true keeps the zoom after it ends and the next moment starts from there; hold=false stays `stay` s, then eases back over `back` s.
       The focus point moves smoothly between moments (no jump). Use it for an emotional beat: {at: lineStart, dur: 2.5, to: 1.3, x: 50, y: 40}.
     hand: 0..1 handheld feel, smooth seeded sway (position + a little roll) that never stops. 0.3 = calm, 0.6 = documentary, 1 = nervous. hz=0.8 speed, seed=3.
       It adds a small overscan (up to 4.5% zoom) so no edge shows.
     breathe: scale amount of a slow in-out breathing (0.01 = subtle), period 4 s.
     pan: {at, dur=3, dx=0, dy=0, kind='inOut'} or an array of them; moves the camera by dx,dy px and holds. Give the scene extra size or it shows the edge.
     depths: layer depths for an array target (0 far .. 1 near). Default 0.2 .. 1 from first to last. Far layers move and zoom less, near layers more.
   FX.cam.state(t, opts) returns {s, x, y, dx, dy, rot, hx, hy, hand} without touching the DOM (used by the test). */
(() => {
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  const lerp = (a, b, k) => a + (b - a) * k;
  const EASE = {
    inOut: (k) => k * k * (3 - 2 * k),
    soft: (k) => k * k * k * (k * (6 * k - 15) + 10),
    out: (k) => 1 - (1 - k) * (1 - k),
    in: (k) => k * k,
    linear: (k) => k,
  };
  const ez = (name) => EASE[name] || EASE.inOut;
  // seeded smooth value noise, -1..1: the same (x, seed) always gives the same number
  const hash = (i, s) => { const v = Math.sin(i * 127.1 + s * 311.7 + 19.19) * 43758.5453; return v - Math.floor(v); };
  const noise = (x, s) => { const i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f); return (hash(i, s) * (1 - u) + hash(i + 1, s) * u) * 2 - 1; };
  const num = (v, d) => (typeof v === "number" && isFinite(v) ? v : d);

  function state(t, o = {}) {
    // 1. push-in moments (scale s and focus x,y in %)
    let cur = { s: 1, x: 50, y: 50 }, res = cur;
    const moms = (Array.isArray(o.moments) ? o.moments : []).slice().sort((a, b) => num(a.at, 0) - num(b.at, 0));
    for (const m of moms) {
      const at = num(m.at, 0);
      if (t < at) break;
      const d = Math.max(0.001, num(m.dur, 2)), to = num(m.to, 1.2), mx = num(m.x, 50), my = num(m.y, 50), e = ez(m.kind);
      const tEnd = at + d;
      if (t < tEnd) { const k = e(clamp((t - at) / d)); res = { s: lerp(cur.s, to, k), x: lerp(cur.x, mx, k), y: lerp(cur.y, my, k) }; break; }
      if (m.hold !== false) { cur = { s: to, x: mx, y: my }; res = cur; continue; }
      const t2 = tEnd + Math.max(0, num(m.stay, 0)), bk = Math.max(0.001, num(m.back, d));
      if (t < t2) { res = { s: to, x: mx, y: my }; break; }
      if (t < t2 + bk) { const kb = e(clamp((t - t2) / bk)); res = { s: lerp(to, cur.s, kb), x: lerp(mx, cur.x, kb), y: lerp(my, cur.y, kb) }; break; }
      res = cur; // fully back: the next moment starts from the old state
    }
    let s = res.s;
    // 2. slow breathing
    const br = num(o.breathe, 0);
    if (br) s *= 1 + br * Math.sin((t * Math.PI * 2) / 4);
    // 3. pans (hold their end value)
    let dx = 0, dy = 0;
    const pans = Array.isArray(o.pan) ? o.pan : o.pan ? [o.pan] : [];
    for (const pn of pans) {
      const k = ez(pn.kind)(clamp((t - num(pn.at, 0)) / Math.max(0.001, num(pn.dur, 3))));
      dx += num(pn.dx, 0) * k; dy += num(pn.dy, 0) * k;
    }
    // 4. handheld sway in units of the box width (applied later as px) and roll in degrees
    const hand = clamp(num(o.hand, 0)), hz = num(o.hz, 0.8), sd = num(o.seed, 3);
    const hx = hand ? (noise(t * hz, sd) * 0.65 + noise(t * hz * 2.3 + 10, sd + 1) * 0.35) * hand * 0.012 : 0;
    const hy = hand ? (noise(t * hz + 50, sd + 2) * 0.65 + noise(t * hz * 2.1 + 70, sd + 3) * 0.35) * hand * 0.012 : 0;
    const rot = hand ? noise(t * hz * 0.8 + 90, sd + 4) * 0.6 * hand : 0;
    return { s, x: res.x, y: res.y, dx, dy, rot, hx, hy, hand };
  }

  function cam(target, t, o = {}) {
    const els = Array.isArray(target) ? target : [target];
    const st = state(t, o);
    const n = els.length;
    els.forEach((el, i) => {
      if (!el) return;
      const d = Array.isArray(o.depths) && typeof o.depths[i] === "number" ? o.depths[i] : n === 1 ? 1 : 0.2 + (0.8 * i) / (n - 1);
      const w = el.offsetWidth || 1080, h = el.offsetHeight || 1920;
      const sl = 1 + (st.s - 1) * d; // layer zoom
      const fxp = ((st.x - 50) / 100) * w, fyp = ((st.y - 50) / 100) * h; // focus relative to the centre
      const ov = 1 + st.hand * 0.045 * (0.4 + 0.6 * d); // overscan for the handheld sway
      const tx = fxp * (1 - sl) + (st.dx + st.hx * w) * d, ty = fyp * (1 - sl) + (st.dy + st.hy * w) * d;
      const rot = st.rot * (0.5 + 0.5 * d);
      el.style.transformOrigin = "50% 50%";
      el.style.transform = `translate(${tx.toFixed(2)}px,${ty.toFixed(2)}px) rotate(${rot.toFixed(3)}deg) scale(${(sl * ov).toFixed(4)})`;
    });
  }
  FX.cam = cam;
  FX.cam.state = state;
})();
