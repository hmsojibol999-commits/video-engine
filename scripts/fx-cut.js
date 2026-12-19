/* FX.cut: simple page transitions between two stacked elements, no WebGL. Pure function of t (seek-pure). Load after toolbox: <script src="lib/fx-cut.js"></script>.
   FX.cut(a,b,t,{kind:'circle'|'push'|'zoom'|'flash'|'glitch',at,dur:.6,dir:'left'|'right'|'up'|'down',x,y,w,h,color,power}) a = outgoing, b = incoming. Both must be stacked (position:absolute; inset:0) and each its own wrapper: FX.cut sets their opacity, transform, filter, clip-path and visibility. Before at only a shows, after at+dur only b shows. Returns 0..1.
   circle: b opens as a growing circle from (x,y) (default centre). push: a slides out, b slides in (dir = where a goes). zoom: a zooms in, b grows in on top. flash: a burns to white, b fades down from white. glitch: hard swap in the middle with jitter, shifts and hue (power 1).
   One cut at a time per element: a scene that is b of one cut and a of the next must not be in two FX.cut calls in the same seek (each call resets its pair). Run only the active cut and hide the rest (see examples/cut-test.html).
   Choose: same subject = push; focus on a point = circle; big reveal = zoom; shock or impact = flash; tech or error = glitch; new topic with a special look = FX.transition (WebGL, 337 names). */
(function () {
  const FX = (window.FX = window.FX || {});
  const clamp = (x) => Math.min(1, Math.max(0, x));
  const num = (v, d) => (v == null || Number.isNaN(Number(v)) ? d : Number(v));
  const inOut = (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
  const rand = (n) => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };
  const reset = (el) => { const s = el.style; s.opacity = 1; s.transform = ""; s.filter = ""; s.clipPath = ""; s.visibility = "visible"; };
  const hide = (el) => { el.style.visibility = "hidden"; el.style.opacity = 0; };
  function cut(a, b, t, o = {}) {
    const kind = o.kind || "circle", at = num(o.at, 0), dur = num(o.dur, 0.6);
    const k = dur <= 0 ? (t >= at ? 1 : 0) : clamp((t - at) / dur), e = inOut(k);
    reset(a); reset(b);
    if (k <= 0) { hide(b); return 0; }
    if (k >= 1) { hide(a); return 1; }
    if (kind === "circle") {
      const W = num(o.w, window.innerWidth || 1080), H = num(o.h, window.innerHeight || 1920);
      const x = num(o.x, W / 2), y = num(o.y, H / 2);
      b.style.clipPath = `circle(${Math.round(e * Math.hypot(W, H))}px at ${x}px ${y}px)`;
    } else if (kind === "push") {
      const d = o.dir || "left", ax = d === "left" || d === "right" ? "X" : "Y", sg = d === "left" || d === "up" ? -1 : 1;
      a.style.transform = `translate${ax}(${sg * e * 100}%)`;
      b.style.transform = `translate${ax}(${-sg * (1 - e) * 100}%)`;
    } else if (kind === "zoom") {
      a.style.transform = `scale(${1 + 0.5 * e})`;
      b.style.transform = `scale(${0.75 + 0.25 * e})`;
      b.style.opacity = e;
    } else if (kind === "flash") {
      const pw = num(o.power, 6);
      if (e < 0.5) { a.style.filter = `brightness(${1 + pw * e * 2})`; hide(b); }
      else { b.style.filter = `brightness(${1 + pw * (2 - 2 * e)})`; hide(a); }
    } else if (kind === "glitch") {
      const pw = num(o.power, 1), s = Math.sin(Math.PI * k), n = Math.floor(t * 30), r = rand(n), r2 = rand(n + 99);
      const on = k < 0.5 ? a : b, off = k < 0.5 ? b : a;
      hide(off);
      on.style.transform = `translateX(${Math.round((r - 0.5) * 120 * s * pw)}px) skewX(${((r2 - 0.5) * 16 * s * pw).toFixed(2)}deg)`;
      on.style.filter = `hue-rotate(${Math.round(r2 * 120 * s * pw)}deg) saturate(${(1 + s * pw).toFixed(2)})`;
    }
    return k;
  }
  FX.cut = cut;
})();
