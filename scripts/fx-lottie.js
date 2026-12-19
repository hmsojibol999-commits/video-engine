/* FX.lottie: Lottie animation as a pure function of t. Load first: <script src="lib/lottie.js"></script> (MIT, lottie-web). */
(() => {
  const made = new WeakMap();
  // el: empty box (it gets an <svg>). data: Lottie JSON object or string, embedded in the page (no network; images must be data: URIs).
  // o: at (start s), speed (1), loop (false), fit (SVG preserveAspectRatio), hold (keep last frame after the end, true). Returns progress 0..1.
  function lottieFx(el, t, data, o = {}) {
    if (!window.lottie) throw new Error('FX.lottie needs <script src="lib/lottie.js"></script> before it');
    const { at = 0, speed = 1, loop = false, fit = "xMidYMid meet", hold = true } = o;
    let m = made.get(el);
    if (!m) {
      const d = typeof data === "string" ? JSON.parse(data) : JSON.parse(JSON.stringify(data));
      const anim = lottie.loadAnimation({ container: el, renderer: "svg", loop: false, autoplay: false, animationData: d, rendererSettings: { preserveAspectRatio: fit } });
      m = { anim, frames: d.op - d.ip, fr: d.fr || 30 };
      made.set(el, m);
    }
    const dur = m.frames / m.fr, local = (t - at) * speed;
    const k = loop ? ((local % dur) + dur) % dur : Math.max(0, Math.min(dur, local));
    el.style.visibility = t < at || (!hold && !loop && local > dur) ? "hidden" : "visible";
    m.anim.goToAndStop(Math.min(k * m.fr, m.frames - 0.01), true); // out-point is exclusive: the very last frame draws nothing
    return k / dur;
  }
  window.FX.lottie = lottieFx;
})();
