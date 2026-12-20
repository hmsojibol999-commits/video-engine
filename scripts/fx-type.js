/* FX.type: extra text styles as a pure function of t (seek-pure). Load after toolbox: <script src="lib/fx-type.js"></script>.
   FX.type(el, t, {style, at, dur, ...}) returns the 0..1 progress. el = one text element; give it its own wrapper (it sets background, text stroke, letter-spacing, opacity).
   style gradient: colors ['#ff5e62','#ff9966','#ffd166'], angle 90, speed 0.3 (colour cycles per second, 0 = still), at, dur (fade in).
   style outline: stroke 4 (px), color '#fff', fill '#fff' (fills in after the outline), fillAt (default at+dur*0.6), at, dur.
   style track: from 0.6 (em), to 0.04 (em), at, dur 1. The letter spacing closes while the text fades in. Wide start spacing can overflow: keep the line short.
   style sheen: color '#fff', shine 'rgba(255,255,255,.95)', at, period 2.4, width 14 (band width in %). A light band sweeps across the text.
   Not for the same element as FX.glow or FX.reveal split spans. Existing text helpers stay: typewriter, reveal, mark, glow, strike, maskReveal, kinetic. */
(function () {
  const FX = (window.FX = window.FX || {});
  const clamp = (x) => Math.min(1, Math.max(0, x));
  const EASE = { out: (x) => 1 - Math.pow(1 - x, 3), inOut: (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2) };
  const prog = (t, at, dur, kind) => (dur <= 0 ? (t >= at ? 1 : 0) : (EASE[kind || "out"] || EASE.out)(clamp((t - at) / dur)));
  const num = (v, d) => (v == null || Number.isNaN(Number(v)) ? d : Number(v));
  function clip(s) {
    s.webkitBackgroundClip = s.backgroundClip = "text";
    s.webkitTextFillColor = "transparent";
    s.color = "transparent";
  }
  function type(el, t, o = {}) {
    const s = el.style, at = num(o.at, 0), style = o.style || "gradient";
    if (style === "gradient") {
      const dur = num(o.dur, 0.6), speed = num(o.speed, 0.3), cols = Array.isArray(o.colors) && o.colors.length > 1 ? o.colors : ["#ff5e62", "#ff9966", "#ffd166"];
      const k = prog(t, at, dur);
      // first colour repeated at the end and the image repeats every width, so a shift of one width looks the same: the loop has no seam
      s.backgroundImage = `linear-gradient(${num(o.angle, 90)}deg,${[...cols, cols[0]].join(",")})`;
      s.backgroundSize = "100% 100%"; s.backgroundRepeat = "repeat-x";
      s.backgroundPosition = `${(((t * speed) % 1) + 1) % 1 * 100}% 0`;
      clip(s); s.opacity = k;
      return k;
    }
    if (style === "outline") {
      const dur = num(o.dur, 0.7), stroke = num(o.stroke, 4), fillAt = num(o.fillAt, at + dur * 0.6), fill = o.fill || "#fff";
      const k = prog(t, at, dur * 0.6), f = prog(t, fillAt, dur * 0.4);
      s.webkitTextStroke = `${stroke}px ${o.color || "#fff"}`;
      s.webkitTextFillColor = f > 0 ? `color-mix(in srgb, ${fill} ${Math.round(f * 100)}%, transparent)` : "transparent";
      s.opacity = k;
      return k;
    }
    if (style === "track") {
      const dur = num(o.dur, 1), from = num(o.from, 0.6), to = num(o.to, 0.04), k = prog(t, at, dur);
      s.letterSpacing = `${from + (to - from) * k}em`;
      s.opacity = clamp(k * 1.6);
      return k;
    }
    if (style === "sheen") {
      const period = Math.max(0.2, num(o.period, 2.4)), w = num(o.width, 14), base = o.color || "#fff", shine = o.shine || "rgba(255,255,255,.95)";
      const on = t >= at, ph = on ? (((t - at) / period) % 1) : 0, pos = -w + ph * (100 + 2 * w);
      s.backgroundImage = on
        ? `linear-gradient(100deg,${base} 0%,${base} ${pos - w}%,${shine} ${pos}%,${base} ${pos + w}%,${base} 100%)`
        : `linear-gradient(${base},${base})`;
      s.backgroundSize = "100% 100%"; s.backgroundRepeat = "no-repeat";
      clip(s); s.opacity = prog(t, at, 0.4);
      return on ? ph : 0;
    }
    return 0;
  }
  FX.type = type;
})();
