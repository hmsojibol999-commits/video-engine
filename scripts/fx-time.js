/* FX.timewarp: slow-mo and hold at emotional beats, as a pure function of t (seek-pure). Load after toolbox: <script src="lib/fx-time.js"></script>.
   s = FX.timewarp(t, segs). Feed s (scene time) into your own animations and FX calls instead of t; voice, music and captions keep real t.
   segs: {at, dur, rate=0.25, recover=0} or an array. rate 0 = freeze (hold). Inside a segment the scene runs at `rate`; afterwards the scene
   lags by the lost time (dur*(1-rate)), unless recover>0: for `recover` s the scene runs faster so it catches up with real t again.
   Overlapping segments: the later one starts when the earlier one ends. FX.timewarp.rate(t, segs) gives the speed at t. */
(function () {
  const FX = (window.FX = window.FX || {});
  function prep(segs) {
    return (Array.isArray(segs) ? segs : [segs]).filter(Boolean)
      .map((g) => ({ at: Number(g.at) || 0, dur: Math.max(0, g.dur == null ? 1 : Number(g.dur)), rate: Math.max(0, g.rate == null ? 0.25 : Number(g.rate)), recover: Math.max(0, Number(g.recover) || 0) }))
      .sort((a, b) => a.at - b.at);
  }
  // pieces: [from, to, rate] in real time, in order; gaps run at 1.
  function pieces(segs) {
    const out = [];
    let cur = 0;
    for (const g of prep(segs)) {
      const from = Math.max(g.at, cur), to = from + Math.max(0, g.dur - (from - g.at));
      if (from > cur) out.push([cur, from, 1]);
      if (to > from) out.push([from, to, g.rate]);
      cur = Math.max(cur, to);
      const lag = (to - from) * (1 - g.rate);
      if (g.recover > 0 && lag > 0) { out.push([cur, cur + g.recover, 1 + lag / g.recover]); cur += g.recover; }
    }
    return { list: out, end: cur };
  }
  function timewarp(t, segs) {
    if (t <= 0) return t;
    const { list, end } = pieces(segs);
    let s = 0;
    for (const [a, b, r] of list) {
      if (t < b) return s + (t - a) * r;
      s += (b - a) * r;
    }
    return s + (t - end);
  }
  timewarp.rate = function (t, segs) {
    for (const [a, b, r] of pieces(segs).list) if (t >= a && t < b) return r;
    return 1;
  };
  FX.timewarp = timewarp;
})();
