/* FX.character: vector people as a pure function of t (sharp at any size). Load after toolbox: <script src="lib/fx-characters.js"></script>.
   FX.character(el, t, {who:'boy'|'girl'|'man'|'woman', colors:{skin,hair,shirt,pants,shoes}, hair:'short'|'long'|'bun',
     at:0, pop:0.4, flip:false, look:0, talk:[[s,e],...], keys:[{t, pose, expr, look}]})
   poses: idle talk explain point wave cheer hips shrug think walk run sit clap jump hug thumbsup facepalm
   exprs: neutral happy surprised sad angry cry laugh scared love tired proud shy
   age:'adult'|'child'|'elder' (child = smaller, bigger head; elder = grey hair, glasses, stoop), glasses:true|false,
   prop:'phone'|'book'|'bag'|'cup'|'laptop' (also per key {t,prop}; propHand:'L'|'R', default phone/cup R, book/bag L; laptop sits on the lap, best with pose sit)
   walk/run/jump move in place (front view); move the el with CSS if the person must travel.
   words:[[s,e,'text'],...] or [{text,start,end}] = lip sync (mouth opens per syllable inside each word, closes between words; replaces talk). Bangla words work (syllables from duration).
   emo:[[s,e,'sad'],...] = face from the voice emotion tag: happy excited sad angry scared whisper tender serious funny tired ('sad@woman' ok; a plain expr name works too); fades in/out 0.25 s over the keys.
   look: number | 'left'|'right'|'center' (screen side) | element or CSS selector (eyes and head turn toward it); also per key {t,look}.
   el: empty box with a size; the SVG fills it and stands on the bottom edge. */
(() => {
  const made = new WeakMap();
  let uid = 0;
  const PRESETS = {
    boy:   { skin: "#f2c6a0", hair: "#2a2438", hairStyle: "short", shirt: "#1fb6a6", pants: "#33415f", shoes: "#f4f1e8", cheek: "#f29b8b" },
    girl:  { skin: "#e9b48f", hair: "#c24d12", hairStyle: "long",  shirt: "#ff8a3d", pants: "#f7e6c4", shoes: "#ffffff", cheek: "#f08a7a" },
    man:   { skin: "#c98f68", hair: "#1c1c1c", hairStyle: "short", shirt: "#e5484d", pants: "#2d3748", shoes: "#f4f1e8", cheek: "#d9776a" },
    woman: { skin: "#f6d2b8", hair: "#3b2a20", hairStyle: "bun",   shirt: "#6c63ff", pants: "#2d3748", shoes: "#ffffff", cheek: "#f29b8b" },
  };
  const S = Math.sin, ab = Math.abs, mx = Math.max;
  // arm angles in degrees [left upper, left fore, right upper, right fore]; 0 = hanging down, + = clockwise
  const POSES = {
    idle:    () => [5, -4, -5, 4],
    talk:    (t) => [5, -4, -55 + S(t * 3) * 4, -95 + S(t * 4.2) * 8],
    explain: (t) => [30, 40 + S(t * 2.6) * 6, -55, -95 + S(t * 3.4) * 8],
    point:   () => [5, -4, -125, 0],
    wave:    (t) => [5, -4, -150, -20 + S(t * 9) * 25],
    cheer:   (t) => [155 + S(t * 8) * 4, 10, -155 - S(t * 8) * 4, -10],
    hips:    () => [40, -75, -40, 75],
    shrug:   () => [40, 100, -40, -100],
    think:   (t) => [5, -4, 10, 150 + S(t * 1.8) * 3],
    walk:    (t) => { const s = S(t * 6); return [8 + 8 * s, -5, -(8 - 8 * s), 5]; },
    run:     (t) => { const s = S(t * 10); return [35 + 15 * s, 80, -(35 - 15 * s), -80]; },
    sit:     () => [12, -10, -12, 10],
    clap:    (t) => { const c = (S(t * 14) + 1) / 2; return [-35, -115 - 28 * c, 35, 115 + 28 * c]; },
    jump:    (t) => { const j = mx(0, S(t * 5)); return [30 + 110 * j, 10, -(30 + 110 * j), -10]; },
    hug:     (t) => [-45 - 2 * S(t * 3), -100, 45 + 2 * S(t * 3), 100],
    thumbsup:(t) => [5, -4, -40, -140 + S(t * 5) * 3],
    facepalm:() => [5, -4, 90, 120],
  };
  // body extras per pose: leg angles a/b, foot lift up/ub, sit drop (px), lift of whole body, lean, thumbs, seat, head tilt
  const XT = {
    walk:    (t) => { const s = S(t * 6); return { la: 6 + 8 * s, lb: -(6 - 8 * s), ul: mx(0, s) * 14, ur: mx(0, -s) * 14, lift: -ab(S(t * 6)) * 5 }; },
    run:     (t) => { const s = S(t * 10); return { la: 10 + 14 * s, lb: -(10 - 14 * s), ul: mx(0, s) * 30, ur: mx(0, -s) * 30, lean: 6, lift: -ab(S(t * 10)) * 12 }; },
    sit:     () => ({ sit: 100, seat: 1 }),
    jump:    (t) => { const j = S(t * 5); return j > 0 ? { lift: -110 * j } : { sit: -j * 26 }; },
    thumbsup:() => ({ thumbR: 1 }),
    facepalm:() => ({ head: 9, sit: 0 }),
  };
  const XZ = { la: 0, lb: 0, ul: 0, ur: 0, sit: 0, lift: 0, lean: 0, thumbL: 0, thumbR: 0, seat: 0, head: 0 };
  // expressions: brow dy, brow tilt (inner end lower = +), mouth type, plus optional extras
  const EXPRS = {
    neutral:   { dy: 0,   tilt: 0,   mouth: "line" },
    happy:     { dy: -3,  tilt: -2,  mouth: "smile" },
    surprised: { dy: -12, tilt: -3,  mouth: "o", wide: 1.15 },
    sad:       { dy: 2,   tilt: -7,  mouth: "frown" },
    angry:     { dy: 3,   tilt: 8,   mouth: "frown" },
    cry:       { dy: 3,   tilt: -9,  mouth: "wail", lid: 0.5, tear: 1, head: 3, shake: 1 },
    laugh:     { dy: -4,  tilt: -3,  mouth: "laugh", arc: 1, bounce: 3 },
    scared:    { dy: -10, tilt: -9,  mouth: "wobble", wide: 1.2, sweat: 1, shake: 1.5 },
    love:      { dy: -3,  tilt: -3,  mouth: "smile", heart: 1, blush: 0.95, head: -4 },
    tired:     { dy: 4,   tilt: 0,   mouth: "flat", lid: 0.5, head: 6 },
    proud:     { dy: -5,  tilt: 0,   mouth: "smile", lid: 0.3, head: -4 },
    shy:       { dy: 0,   tilt: -5,  mouth: "smallsmile", blush: 1, lookY: 0.9, head: 6 },
  };
  const NUM = { dy: 0, tilt: 0, lid: 0, wide: 1, arc: 0, heart: 0, tear: 0, sweat: 0, blush: 0.55, lookY: 0, head: 0, shake: 0, bounce: 0 };
  const AG = { adult: { s: 1, h: 1.2, st: 0 }, child: { s: 0.7, h: 1.55, st: 0 }, elder: { s: 0.96, h: 1.2, st: 6 } };
  const PROPS = ["phone", "book", "bag", "cup"], PROPHAND = { phone: "R", book: "L", bag: "L", cup: "R" };
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  const EMO = { happy: "happy", excited: "happy", sad: "sad", angry: "angry", scared: "scared", whisper: "neutral", tender: "love", serious: "neutral", funny: "laugh", tired: "tired" };
  const emoExpr = (e) => EXPRS[e] ? e : (EMO[String(e || "").split("@")[0]] || "neutral");
  const VOW = { a: 1, o: 0.85, e: 0.7, i: 0.5, u: 0.55, y: 0.5 };
  // lip sync: mouth openness 0..1 at time t from word times (pure function of t)
  function wordMouth(words, t) {
    for (const w of words) {
      const A = Array.isArray(w), s = A ? w[0] : (w.start != null ? w.start : w.s), e = A ? w[1] : (w.end != null ? w.end : w.e);
      if (!(t >= s && t < e)) continue;
      const vs = String((A ? w[2] : w.text) || "").toLowerCase().match(/[aeiouy]+/g) || [];
      const n = Math.max(1, vs.length || Math.round((e - s) / 0.18)), ph = (t - s) / (e - s) * n, k = Math.min(n - 1, Math.floor(ph));
      const v = vs[k] ? (VOW[vs[k][0]] || 0.7) : 0.7;
      return Math.pow(Math.max(0, S(Math.PI * (ph - k))), 0.6) * v;
    }
    return 0;
  }
  // eye/head direction: number (local), 'left'|'right'|'center' (screen), element or selector
  function lookVal(v, el, flip) {
    if (typeof v === "number") return v;
    if (v == null) return 0;
    const f = flip ? -1 : 1;
    if (v === "left") return -f;
    if (v === "right") return f;
    if (v === "center") return 0;
    const o2 = typeof v === "string" ? document.querySelector(v) : v;
    if (!o2 || !o2.getBoundingClientRect) return 0;
    const a = el.getBoundingClientRect(), b = o2.getBoundingClientRect();
    const dx = (b.left + b.width / 2) - (a.left + a.width / 2);
    return Math.abs(dx) < 20 ? 0 : f * Math.sign(dx) * clamp(Math.abs(dx) / 160, 0.6, 1);
  }
  const ease = (x) => x * x * (3 - 2 * x);
  const back = (x) => { const c = 1.70158; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); };
  const mixN = (A, B, w, Z) => { const r = {}; for (const k in Z) { const a = A[k] == null ? Z[k] : A[k], b = B[k] == null ? Z[k] : B[k]; r[k] = a + (b - a) * w; } return r; };

  function hairBack(style, c) {
    if (style === "long") return `<path d="M132 190 Q118 118 200 110 Q282 118 268 190 L278 335 Q242 348 232 300 L168 300 Q158 348 122 335 Z" fill="${c}"/>`;
    return "";
  }
  function hairFront(style, c) {
    if (style === "long") return `<path d="M136 188 Q146 116 200 118 Q254 116 264 188 Q238 150 200 146 Q160 150 136 188 Z" fill="${c}"/>`;
    if (style === "bun") return `<circle cx="200" cy="98" r="27" fill="${c}"/><path d="M136 184 Q132 112 200 112 Q268 112 264 184 Q244 144 200 142 Q156 144 136 184 Z" fill="${c}"/>`;
    return `<path d="M136 184 Q126 104 200 106 Q274 104 264 184 Q252 138 214 136 Q196 150 178 140 Q148 142 136 184 Z" fill="${c}"/>`;
  }
  function propSvg(p, n) {
    const g = (ty, inner) => `<g id="${p}pr${n}${ty}" opacity="0">${inner}</g>`;
    return g("phone", `<rect x="-14" y="56" width="28" height="52" rx="6" fill="#1c1f2e"/><rect x="-10" y="61" width="20" height="38" rx="3" fill="#59c3ff"/>`)
      + g("book", `<rect x="-32" y="52" width="64" height="76" rx="5" fill="#e0524d"/><rect x="-32" y="52" width="9" height="76" rx="3" fill="#a52f2b"/><rect x="-18" y="68" width="38" height="6" rx="3" fill="#fff" opacity="0.8"/><rect x="-18" y="82" width="28" height="6" rx="3" fill="#fff" opacity="0.8"/>`)
      + g("bag", `<path d="M-13 118 Q0 78 13 118" stroke="#5b3fc9" stroke-width="7" fill="none" stroke-linecap="round"/><rect x="-36" y="116" width="72" height="62" rx="12" fill="#8a5cf6"/><rect x="-36" y="132" width="72" height="8" fill="#000" opacity="0.15"/>`)
      + g("cup", `<path d="M14 76 Q34 76 34 90 Q34 104 14 104" stroke="#f4f1e8" stroke-width="6" fill="none"/><rect x="-16" y="62" width="30" height="46" rx="7" fill="#f4f1e8"/><rect x="-16" y="70" width="30" height="10" fill="#b5651d"/>`);
  }
  function arm(p, side, c) {
    const x = side < 0 ? 140 : 260, n = side < 0 ? "L" : "R";
    return `<g id="${p}${n}u" transform="translate(${x} 305)">
      <rect x="-17" y="0" width="34" height="98" rx="17" fill="${c.skin}"/>
      <g id="${p}${n}f" transform="translate(0 90)">
        <rect x="-16" y="-6" width="32" height="88" rx="16" fill="${c.skin}"/>
        <rect id="${p}th${n}" x="-7" y="94" width="14" height="30" rx="7" fill="${c.skin}" opacity="0"/>
        ${propSvg(p, n)}
        <circle cx="0" cy="86" r="20" fill="${c.skin}"/>
      </g>
      <rect x="-21" y="-10" width="42" height="58" rx="19" fill="${c.shirt}"/>
      <rect x="-21" y="40" width="42" height="8" rx="4" fill="#000" opacity="0.14"/>
    </g>`;
  }
  function build(p, c) {
    const eyeArc = (x) => `<path id="${p}ac${x}" d="M${x - 10} 193 Q${x} 178 ${x + 10} 193" stroke="#1d1b26" stroke-width="5" stroke-linecap="round" fill="none" opacity="0"/>`;
    const heart = (x) => `<path id="${p}ht${x}" d="M${x} 200 C${x - 18} 186 ${x - 8} 174 ${x} 184 C${x + 8} 174 ${x + 18} 186 ${x} 200 Z" fill="#ff4d6d" opacity="0"/>`;
    const tear = (x, i) => `<ellipse id="${p}tr${x}_${i}" cx="${x}" cy="210" rx="5" ry="8" fill="#7fd0ff" opacity="0"/>`;
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 800" width="100%" height="100%" preserveAspectRatio="xMidYMax meet" style="display:block;overflow:visible">
    <g id="${p}root">
      <ellipse id="${p}sh" cx="200" cy="782" rx="95" ry="11" fill="#000" opacity="0.18"/>
      <g id="${p}seat" opacity="0"><rect x="112" y="606" width="176" height="18" rx="7" fill="#8a6a4a"/><rect x="128" y="622" width="14" height="146" fill="#6d5238"/><rect x="258" y="622" width="14" height="146" fill="#6d5238"/></g>
      <g id="${p}lgL"><rect x="140" y="500" width="58" height="250" rx="16" fill="${c.pants}"/><ellipse cx="163" cy="766" rx="40" ry="17" fill="${c.shoes}"/></g>
      <g id="${p}lgR"><rect x="202" y="500" width="58" height="250" rx="16" fill="${c.pants}"/><ellipse cx="237" cy="766" rx="40" ry="17" fill="${c.shoes}"/></g>
      <g id="${p}body">
        <rect x="183" y="236" width="34" height="62" rx="12" fill="${c.skin}"/>
        <path d="M135 300 Q135 278 165 276 L235 276 Q265 278 265 300 L270 500 Q270 516 254 516 L146 516 Q130 516 130 500 Z" fill="${c.shirt}"/>
        <path d="M200 276 L235 276 Q265 278 265 300 L270 500 Q270 516 254 516 L200 516 Z" fill="#000" opacity="0.09"/>
        <path d="M180 276 L200 306 L220 276 Z" fill="${c.skin}"/>
        <g id="${p}head">
          ${hairBack(c.hairStyle, c.hair)}
          <circle cx="138" cy="196" r="13" fill="${c.skin}"/><circle cx="262" cy="196" r="13" fill="${c.skin}"/>
          <ellipse cx="200" cy="190" rx="63" ry="72" fill="${c.skin}"/>
          ${hairFront(c.hairStyle, c.hair)}
          <circle id="${p}ckL" cx="158" cy="216" r="11" fill="${c.cheek}" opacity="0.55"/><circle id="${p}ckR" cx="242" cy="216" r="11" fill="${c.cheek}" opacity="0.55"/>
          <g id="${p}eyes">
            <g id="${p}eL"><ellipse cx="173" cy="190" rx="8" ry="10" fill="#1d1b26"/><circle cx="176" cy="186" r="3" fill="#fff"/></g>
            <g id="${p}eR"><ellipse cx="227" cy="190" rx="8" ry="10" fill="#1d1b26"/><circle cx="230" cy="186" r="3" fill="#fff"/></g>
          </g>
          ${eyeArc(173)}${eyeArc(227)}${heart(173)}${heart(227)}
          ${c.glasses ? `<g><circle cx="173" cy="190" r="17" stroke="#2b2b35" stroke-width="4" fill="none"/><circle cx="227" cy="190" r="17" stroke="#2b2b35" stroke-width="4" fill="none"/><path d="M190 190 L210 190" stroke="#2b2b35" stroke-width="4"/></g>` : ""}
          ${tear(166, 0)}${tear(166, 1)}${tear(234, 0)}${tear(234, 1)}
          <path id="${p}sw" d="M258 136 Q270 156 258 164 Q246 156 258 136 Z" fill="#8fd8ff" opacity="0"/>
          <path id="${p}bL" d="" stroke="${c.hair}" stroke-width="6" stroke-linecap="round" fill="none"/>
          <path id="${p}bR" d="" stroke="${c.hair}" stroke-width="6" stroke-linecap="round" fill="none"/>
          <path id="${p}mf" d="" fill="#4a1722"/>
          <path id="${p}mt" d="" fill="#ef7f8e"/>
          <path id="${p}ml" d="" stroke="#4a1722" stroke-width="5" stroke-linecap="round" fill="none"/>
        </g>
        <g id="${p}lap" opacity="0"><rect x="150" y="468" width="100" height="10" rx="4" fill="#9aa0b4"/><rect x="158" y="402" width="84" height="68" rx="7" fill="#cfd3dc"/><circle cx="200" cy="436" r="8" fill="#9aa0b4"/></g>
        ${arm(p, -1, c)}
        ${arm(p, 1, c)}
      </g>
    </g></svg>`;
  }

  function characterFx(el, t, o = {}) {
    let m = made.get(el);
    if (!m) {
      const base = PRESETS[o.who || "boy"] || PRESETS.boy;
      const c = Object.assign({}, base, o.colors || {});
      if (o.hair) c.hairStyle = o.hair;
      const age = o.age || "adult";
      if (age === "elder" && !(o.colors && o.colors.hair)) c.hair = "#d9d9e2";
      c.glasses = o.glasses != null ? !!o.glasses : age === "elder";
      const p = "c" + ++uid + "_";
      el.innerHTML = build(p, c);
      const g = (id) => el.querySelector("#" + p + id);
      m = { p, g, root: g("root"), body: g("body"), head: g("head"), eL: g("eL"), eR: g("eR"), eyes: g("eyes"),
        bL: g("bL"), bR: g("bR"), mf: g("mf"), mt: g("mt"), ml: g("ml"),
        Lu: g("Lu"), Lf: g("Lf"), Ru: g("Ru"), Rf: g("Rf"),
        lgL: g("lgL"), lgR: g("lgR"), seat: g("seat"), sh: g("sh"), ckL: g("ckL"), ckR: g("ckR"), sw: g("sw"),
        thL: g("thL"), thR: g("thR"),
        acL: g("ac173"), acR: g("ac227"), htL: g("ht173"), htR: g("ht227"),
        tr: [g("tr166_0"), g("tr166_1"), g("tr234_0"), g("tr234_1")] };
      m.age = age; m.lap = g("lap");
      m.pr = {};
      for (const h of ["L", "R"]) for (const ty of PROPS) m.pr[h + ty] = g("pr" + h + ty);
      made.set(el, m);
    }
    const at = o.at || 0, pop = o.pop == null ? 0.4 : o.pop;
    const keys = (o.keys && o.keys.length ? o.keys : [{ t: 0, pose: "idle", expr: "neutral" }]).slice().sort((a, b) => a.t - b.t);
    if (t < at) { el.style.visibility = "hidden"; return 0; }
    el.style.visibility = "visible";
    let i = 0;
    for (let k = 0; k < keys.length; k++) if (keys[k].t <= t) i = k;
    const cur = keys[i], prev = keys[i - 1] || cur;
    const w = i === 0 ? 1 : ease(clamp((t - cur.t) / 0.35, 0, 1));
    const aP = (POSES[prev.pose] || POSES.idle)(t), aC = (POSES[cur.pose] || POSES.idle)(t);
    const ang = aP.map((v, k) => v + (aC[k] - v) * w);
    m.Lu.setAttribute("transform", `translate(140 305) rotate(${ang[0].toFixed(2)})`);
    m.Lf.setAttribute("transform", `translate(0 90) rotate(${ang[1].toFixed(2)})`);
    m.Ru.setAttribute("transform", `translate(260 305) rotate(${ang[2].toFixed(2)})`);
    m.Rf.setAttribute("transform", `translate(0 90) rotate(${ang[3].toFixed(2)})`);

    // body extras: legs, sit, jump, lean, thumbs
    const xP = XT[prev.pose] ? XT[prev.pose](t) : {}, xC = XT[cur.pose] ? XT[cur.pose](t) : {};
    const x = mixN(xP, xC, w, XZ);
    const sy = (250 - x.sit) / 250;
    const leg = (grp, hx, a, up) => grp.setAttribute("transform", `translate(0 ${(x.sit - up).toFixed(2)}) translate(${hx} 500) rotate(${a.toFixed(2)}) scale(1 ${sy.toFixed(4)}) translate(${-hx} -500)`);
    leg(m.lgL, 169, x.la, x.ul); leg(m.lgR, 231, x.lb, x.ur);
    m.seat.setAttribute("opacity", x.seat.toFixed(3));
    m.seat.setAttribute("transform", `translate(0 ${(x.sit - 100 * x.seat).toFixed(2)})`);
    m.thL.setAttribute("opacity", x.thumbL.toFixed(3)); m.thR.setAttribute("opacity", x.thumbR.toFixed(3));
    const pk = cur.prop !== undefined ? cur.prop : o.prop, pHand = o.propHand || PROPHAND[pk] || "R";
    for (const h of ["L", "R"]) for (const ty of PROPS) m.pr[h + ty].setAttribute("opacity", pk === ty && h === pHand ? 1 : 0);
    m.lap.setAttribute("opacity", pk === "laptop" ? 1 : 0);

    const eP = EXPRS[prev.expr] || EXPRS.neutral, eC = EXPRS[cur.expr] || EXPRS.neutral;
    let E = mixN(eP, eC, w, NUM), mouthType = eC.mouth;
    for (const s of o.emo || []) {
      const dIn = t - s[0], dOut = t - s[1];
      if (dIn < 0 || dOut > 0.25) continue;
      const em = EXPRS[emoExpr(s[2])], w2 = dOut <= 0 ? ease(clamp(dIn / 0.25, 0, 1)) : 1 - ease(clamp(dOut / 0.25, 0, 1));
      E = mixN(E, em, w2, NUM);
      if (w2 > 0.5) mouthType = em.mouth;
    }
    const dy = E.dy, tilt = E.tilt;
    const lp = lookVal(prev.look, el, o.flip), lc = lookVal(cur.look, el, o.flip);
    const look = lp + (lc - lp) * w + lookVal(o.look, el, o.flip);
    // blink every 3.2 s for 0.14 s
    const ph = (t + 0.9) % 3.2, bl = ph < 0.14 ? Math.abs(ph / 0.07 - 1) : 1;
    const sur = E.wide;
    for (const [grp, ex] of [[m.eL, 173], [m.eR, 227]]) {
      grp.setAttribute("transform", `translate(${(look * 4).toFixed(2)} ${(E.lookY * 5).toFixed(2)}) translate(${ex} 190) scale(${sur.toFixed(3)} ${(Math.max(0.08, bl * (1 - E.lid)) * sur).toFixed(3)}) translate(${-ex} -190)`);
    }
    m.eyes.setAttribute("opacity", (1 - Math.max(E.arc, E.heart)).toFixed(3));
    m.acL.setAttribute("opacity", E.arc.toFixed(3)); m.acR.setAttribute("opacity", E.arc.toFixed(3));
    const hp = 1 + 0.12 * S(t * 6);
    for (const [h, hx] of [[m.htL, 173], [m.htR, 227]]) {
      h.setAttribute("opacity", E.heart.toFixed(3));
      h.setAttribute("transform", `translate(${hx} 190) scale(${hp.toFixed(3)}) translate(${-hx} -190)`);
    }
    m.ckL.setAttribute("opacity", E.blush.toFixed(3)); m.ckR.setAttribute("opacity", E.blush.toFixed(3));
    // tears: two drops per eye, falling in a loop (pure function of t)
    m.tr.forEach((d, n) => {
      const pp = ((t * 1.1 + (n % 2) * 0.5 + (n > 1 ? 0.2 : 0)) % 1 + 1) % 1;
      d.setAttribute("cy", (204 + pp * 66).toFixed(1));
      d.setAttribute("opacity", (E.tear * 0.9 * (pp < 0.15 ? pp / 0.15 : pp > 0.8 ? (1 - pp) / 0.2 : 1)).toFixed(3));
    });
    m.sw.setAttribute("opacity", E.sweat.toFixed(3));
    m.sw.setAttribute("transform", `translate(0 ${(((t * 0.8) % 1) * 14).toFixed(2)})`);

    const by = 164 + dy;
    m.bL.setAttribute("d", `M156 ${(by - tilt).toFixed(1)} L190 ${(by + tilt).toFixed(1)}`);
    m.bR.setAttribute("d", `M210 ${(by + tilt).toFixed(1)} L244 ${(by - tilt).toFixed(1)}`);

    // mouth
    let a = 0;
    if (o.words && o.words.length) a = wordMouth(o.words, t);
    else for (const s of o.talk || []) if (t >= s[0] && t <= s[1]) a = Math.abs(S(t * 15)) * (0.55 + 0.45 * S(t * 6.7 + 1));
    const type = mouthType, cx = 200, cy = 236;
    let mf = "", mt = "", ml = "";
    if (a > 0.02) {
      const h = 4 + 20 * a, wd = type === "smile" || type === "laugh" ? 24 : 18;
      mf = `M${cx - wd} ${cy - 2} Q${cx} ${cy - 2 + h * 1.6} ${cx + wd} ${cy - 2} Q${cx} ${cy - 6} ${cx - wd} ${cy - 2} Z`;
      mt = `M${cx - wd * 0.55} ${cy - 2 + h * 1.15} Q${cx} ${cy - 2 + h * 0.8} ${cx + wd * 0.55} ${cy - 2 + h * 1.15} Q${cx} ${cy - 2 + h * 1.5} ${cx - wd * 0.55} ${cy - 2 + h * 1.15} Z`;
    } else if (type === "smile") {
      mf = `M${cx - 26} ${cy - 6} Q${cx} ${cy + 30} ${cx + 26} ${cy - 6} Q${cx} ${cy + 2} ${cx - 26} ${cy - 6} Z`;
      mt = `M${cx - 12} ${cy + 12} Q${cx} ${cy + 6} ${cx + 12} ${cy + 12} Q${cx} ${cy + 22} ${cx - 12} ${cy + 12} Z`;
    } else if (type === "o") {
      mf = `M${cx - 11} ${cy + 2} Q${cx - 11} ${cy - 14} ${cx} ${cy - 14} Q${cx + 11} ${cy - 14} ${cx + 11} ${cy + 2} Q${cx + 11} ${cy + 20} ${cx} ${cy + 20} Q${cx - 11} ${cy + 20} ${cx - 11} ${cy + 2} Z`;
    } else if (type === "frown") {
      ml = `M${cx - 18} ${cy + 6} Q${cx} ${cy - 8} ${cx + 18} ${cy + 6}`;
    } else if (type === "wail") {
      mf = `M${cx - 24} ${cy + 18} Q${cx} ${cy - 18} ${cx + 24} ${cy + 18} Z`;
      mt = `M${cx - 12} ${cy + 18} Q${cx} ${cy + 8} ${cx + 12} ${cy + 18} Z`;
    } else if (type === "laugh") {
      const bt = 30 + 16 * ab(S(t * 13));
      mf = `M${cx - 30} ${cy - 8} Q${cx} ${cy + 10} ${cx + 30} ${cy - 8} Q${cx} ${cy + bt + 18} ${cx - 30} ${cy - 8} Z`;
      mt = `M${cx - 14} ${cy + 16 + bt * 0.2} Q${cx} ${cy + 10 + bt * 0.2} ${cx + 14} ${cy + 16 + bt * 0.2} Q${cx} ${cy + 26 + bt * 0.5} ${cx - 14} ${cy + 16 + bt * 0.2} Z`;
    } else if (type === "wobble") {
      ml = `M${cx - 18} ${cy + 4} q6 -8 12 0 t12 0 t12 0`;
    } else if (type === "smallsmile") {
      ml = `M${cx - 10} ${cy + 2} Q${cx + 4} ${cy + 10} ${cx + 14} ${cy - 2}`;
    } else if (type === "flat") {
      ml = `M${cx - 12} ${cy + 4} L${cx + 12} ${cy + 4}`;
    } else {
      ml = `M${cx - 16} ${cy} Q${cx} ${cy + 6} ${cx + 16} ${cy}`;
    }
    m.mf.setAttribute("d", mf); m.mt.setAttribute("d", mt); m.ml.setAttribute("d", ml);

    // life: breathing, head bob, shiver (scared/cry), laugh bounce, tilt
    const ag = AG[m.age] || AG.adult;
    const br = 1 + 0.008 * S(t * 2.4);
    m.body.setAttribute("transform", `translate(0 ${x.sit.toFixed(2)}) rotate(${(x.lean + ag.st).toFixed(2)} 200 516) translate(200 516) scale(${br.toFixed(4)}) translate(-200 -516)`);
    const hx = S(t * 38) * 1.6 * E.shake + look * 3, hy = S(t * 2.4) * 1.6 + ab(S(t * 13)) * -E.bounce, rot = S(t * 1.3) * 1.2 + E.head + x.head;
    m.head.setAttribute("transform", `translate(${hx.toFixed(2)} ${hy.toFixed(2)}) rotate(${rot.toFixed(2)} 200 260) translate(200 276) scale(${ag.h}) translate(-200 -276)`);

    // pop-in + flip + lift (jump/walk)
    const k = pop > 0 ? clamp((t - at) / pop, 0, 1) : 1, sc = pop > 0 ? back(k) : 1;
    const fl = o.flip ? "translate(400 0) scale(-1 1) " : "";
    m.root.setAttribute("transform", `${fl}translate(0 ${x.lift.toFixed(2)}) translate(200 782) scale(${(sc * ag.s).toFixed(4)}) translate(-200 -782)`);
    m.root.setAttribute("opacity", Math.min(1, k * 2.5).toFixed(3));
    m.sh.setAttribute("transform", `translate(0 ${(-x.lift).toFixed(2)}) translate(200 782) scale(${(1 + x.lift / 400).toFixed(3)}) translate(-200 -782)`);
    return k;
  }
  characterFx.presets = PRESETS;
  characterFx.poses = Object.keys(POSES);
  characterFx.exprs = Object.keys(EXPRS);
  window.FX = window.FX || {};
  window.FX.character = characterFx;
})();
