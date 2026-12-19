/* FX.world: SVG places and weather as a pure function of t (sharp at any size). Load after toolbox: <script src="lib/fx-world.js"></script>.
   FX.world(el, t, {place, time, at, dur, weather, weatherAt, cars, seed})
   place: 'room' | 'classroom' | 'street' | 'office' | 'park' (default park). Rebuilt only when the place changes.
   time: 'day' (default) | 'night' | 'sunrise' | 'sunset' | number 0..1 (0 = night, 1 = day). sunrise and sunset move over dur seconds (default 6) starting at `at`:
     sky colours, sun or moon, stars, clouds, lit windows and lamps follow the light.
   weather: 'none' | 'rain' | 'storm' | 'snow'; fades in over 1 s from weatherAt (default 0). Sky and clouds turn grey, rain or snow falls over everything.
   cars: false hides the moving car in 'street'.
   el: empty absolute box. The scene is 9:16 (1080x1920) and fills the box with 'slice', so give it a 9:16 box. The ground or floor line is at y = 1300 of 1920
   (about 68% down): stand FX.character figures with their feet there. Put characters ABOVE it in z-order (later in the DOM). */
(() => {
  const made = new WeakMap();
  let uid = 0;
  const W = 1080, H = 1920;
  const PLACES = ["room", "classroom", "street", "office", "park"];
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  const ease = (p) => p * p * (3 - 2 * p);
  const hex = (c) => { c = c.replace("#", ""); return [parseInt(c.slice(0, 2), 16), parseInt(c.slice(2, 4), 16), parseInt(c.slice(4, 6), 16)]; };
  const mix = (a, b, k) => { const A = hex(a), B = hex(b); return "#" + A.map((v, i) => Math.round(v + (B[i] - v) * k).toString(16).padStart(2, "0")).join(""); };
  const rng = (seed) => { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; };
  const rects = (list) => list.map(([x, y, w, h, f, r]) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${f}"${r ? ` rx="${r}"` : ""}/>`).join("");
  const pot = (x, y, c) => `<rect x="${x}" y="${y}" width="100" height="100" rx="12" fill="${c}"/><g fill="#3a9d5d"><ellipse cx="${x + 50}" cy="${y - 60}" rx="26" ry="72"/><ellipse cx="${x + 50}" cy="${y - 50}" rx="24" ry="66" transform="rotate(-28 ${x + 50} ${y})"/><ellipse cx="${x + 50}" cy="${y - 50}" rx="24" ry="66" transform="rotate(28 ${x + 50} ${y})"/></g>`;
  const tree = (x, y, s, c) => `<g transform="translate(${x} ${y}) scale(${s})"><rect x="-16" y="-260" width="32" height="260" fill="#7a5230"/><circle cx="0" cy="-300" r="110" fill="${c}"/><circle cx="-80" cy="-240" r="80" fill="${c}"/><circle cx="80" cy="-240" r="80" fill="${c}"/></g>`;
  const wins = (x, y, w, h, r) => { let s = ""; for (let yy = y + 30; yy < y + h - 40; yy += 70) for (let xx = x + 22; xx < x + w - 30; xx += 60) if (r() > 0.25) s += `<rect x="${xx}" y="${yy}" width="32" height="42" rx="4" opacity="${(0.55 + r() * 0.45).toFixed(2)}"/>`; return s; };
  const planks = `<path d="M0 1400H1080M0 1530H1080M0 1680H1080M0 1840H1080" stroke="#00000022" stroke-width="4"/>`;

  // each scene: {defs, body, glow}. p = id prefix. r = seeded random.
  const SCENES = {
    room: (p) => ({
      defs: `<clipPath id="${p}wc"><rect x="690" y="280" width="300" height="380"/></clipPath>`,
      body: `<rect width="${W}" height="1300" fill="#ead9c3"/><use href="#${p}sky" clip-path="url(#${p}wc)"/>` +
        `<rect x="690" y="280" width="300" height="380" fill="none" stroke="#fff" stroke-width="14"/><path d="M840 280V660M690 470H990" stroke="#fff" stroke-width="10"/>` +
        rects([[650, 260, 45, 430, "#e07a5f", 10], [985, 260, 45, 430, "#e07a5f", 10], [130, 340, 220, 170, "#fff"]]) +
        `<rect x="130" y="340" width="220" height="170" fill="none" stroke="#8a5a2b" stroke-width="12"/><path d="M150 490L220 400L260 450L300 390L340 490Z" fill="#6bbf8e"/><circle cx="300" cy="380" r="20" fill="#ffd166"/>` +
        `<rect y="1285" width="${W}" height="20" fill="#fff4e6"/><rect y="1300" width="${W}" height="620" fill="#b9885a"/>${planks}` +
        `<ellipse cx="540" cy="1620" rx="420" ry="110" fill="#e07a5f" opacity=".85"/><ellipse cx="540" cy="1620" rx="300" ry="70" fill="#f2cc8f"/>` +
        rects([[70, 1000, 520, 200, "#5b6cff", 40], [50, 1120, 560, 170, "#7280ff", 36], [30, 1070, 90, 220, "#5361e8", 34], [540, 1070, 90, 220, "#5361e8", 34], [150, 1090, 140, 110, "#ffb703", 28]]) + pot(900, 1190, "#c8553d"),
      glow: `<ellipse cx="540" cy="120" rx="760" ry="1000" fill="url(#${p}glg)"/>`,
    }),
    classroom: (p) => ({
      defs: `<clipPath id="${p}wc"><rect x="790" y="790" width="220" height="330"/></clipPath>`,
      body: `<rect width="${W}" height="1300" fill="#e3ecd8"/><rect y="1300" width="${W}" height="620" fill="#c9a46a"/>${planks}<rect y="1285" width="${W}" height="18" fill="#8a6b3d"/>` +
        rects([[110, 250, 860, 460, "#8a5a2b", 10], [135, 275, 810, 410, "#1f4d3a"], [110, 708, 860, 18, "#6b4423"]]) +
        `<path d="M200 400q60-40 120 0t120 0M200 480h300M200 540h220" stroke="#e9f2e1" stroke-width="6" fill="none" stroke-linecap="round" opacity=".8"/>` +
        `<circle cx="540" cy="140" r="70" fill="#fff" stroke="#333" stroke-width="8"/><line id="${p}ch1" x1="540" y1="140" x2="540" y2="98" stroke="#222" stroke-width="8" stroke-linecap="round"/><line id="${p}ch2" x1="540" y1="140" x2="540" y2="84" stroke="#222" stroke-width="5" stroke-linecap="round"/>` +
        `<use href="#${p}sky" clip-path="url(#${p}wc)"/><rect x="790" y="790" width="220" height="330" fill="none" stroke="#fff" stroke-width="12"/><path d="M900 790V1120M790 955H1010" stroke="#fff" stroke-width="8"/>` +
        `<rect x="70" y="790" width="190" height="250" fill="#ffd166" rx="8"/><circle cx="165" cy="880" r="46" fill="#e5484d"/><path d="M105 990L165 920L225 990Z" fill="#1fb6a6"/>` +
        [60, 400, 740].map((x) => rects([[x, 1130, 280, 26, "#b9814a", 8], [x + 30, 1156, 18, 150, "#8a6b3d"], [x + 232, 1156, 18, 150, "#8a6b3d"]])).join(""),
      glow: `<ellipse cx="540" cy="60" rx="800" ry="900" fill="url(#${p}glg)"/>`,
    }),
    street: (p, r) => ({
      defs: "",
      body: `<use href="#${p}sky"/>` +
        [[0, 720, 260, 530, "#6c7a99"], [240, 560, 240, 690, "#8793b3"], [470, 800, 220, 450, "#6c7a99"], [680, 620, 200, 630, "#8793b3"], [860, 700, 260, 550, "#6c7a99"]]
          .map(([x, y, w, h, f]) => rects([[x, y, w, h, f]]) + `<g id="${p}w${x}" class="${p}wins">${wins(x, y, w, h, r)}</g>`).join("") +
        rects([[0, 1230, W, 70, "#b9bcc9"], [0, 1296, W, 8, "#8d90a0"], [0, 1300, W, 620, "#3b3f4a"], [895, 760, 18, 470, "#2b2f3a"]]) +
        `<path d="M904 760Q904 720 850 720" stroke="#2b2f3a" stroke-width="14" fill="none"/><circle cx="850" cy="732" r="22" fill="#ffd166"/>` +
        `<g id="${p}dash" fill="#f1f1f1">${Array.from({ length: 9 }, (_, i) => `<rect x="${i * 180}" y="1700" width="90" height="16" rx="4"/>`).join("")}</g>` +
        `<g id="${p}car"><rect x="0" y="-70" width="220" height="60" rx="18" fill="#e5484d"/><path d="M40 -70L70 -115H150L185 -70Z" fill="#c93a40"/><path d="M78 -72L95 -108H140L165 -72Z" fill="#bfe3ff"/><circle cx="55" cy="-8" r="24" fill="#1b1b1b"/><circle cx="165" cy="-8" r="24" fill="#1b1b1b"/></g>`,
      glow: `<circle cx="850" cy="735" r="300" fill="url(#${p}glg)"/>`,
    }),
    office: (p) => ({
      defs: `<clipPath id="${p}wc"><rect x="90" y="260" width="900" height="560"/></clipPath>`,
      body: `<rect width="${W}" height="1300" fill="#e9edf5"/><rect y="1300" width="${W}" height="620" fill="#7d8497"/><use href="#${p}sky" clip-path="url(#${p}wc)"/>` +
        `<g clip-path="url(#${p}wc)" opacity=".85">${rects([[120, 640, 90, 180, "#5b6785"], [220, 560, 110, 260, "#4d5976"], [340, 610, 80, 210, "#5b6785"], [430, 520, 120, 300, "#4d5976"], [560, 600, 100, 220, "#5b6785"], [670, 500, 110, 320, "#4d5976"], [790, 590, 90, 230, "#5b6785"], [890, 650, 100, 170, "#4d5976"]])}</g>` +
        `<rect x="90" y="260" width="900" height="560" fill="none" stroke="#fff" stroke-width="14"/><path d="M390 260V820M690 260V820" stroke="#fff" stroke-width="8"/>` +
        `<path d="M540 0V120" stroke="#444" stroke-width="6"/><path d="M480 130a60 60 0 0 1 120 0Z" fill="#444"/>` +
        rects([[60, 1090, 960, 34, "#8b5e3c", 6], [90, 1124, 24, 180, "#6e4a2f"], [950, 1124, 24, 180, "#6e4a2f"], [180, 860, 330, 190, "#1d2333", 10], [200, 880, 290, 150, "#3a86ff"], [325, 1050, 40, 40, "#333"], [600, 1050, 150, 40, "#cfd5e3", 6]]) +
        `<path d="M215 1000L275 950L330 985L390 920L470 960" stroke="#fff" stroke-width="6" fill="none" opacity=".8"/>` + pot(900, 1190, "#6c63ff"),
      glow: `<ellipse cx="540" cy="140" rx="780" ry="900" fill="url(#${p}glg)"/>`,
    }),
    park: (p, r) => ({
      defs: "",
      body: `<use href="#${p}sky"/><ellipse cx="250" cy="1250" rx="520" ry="260" fill="#86d19a"/><ellipse cx="850" cy="1260" rx="560" ry="210" fill="#6fc48a"/>` +
        `<rect y="1240" width="${W}" height="680" fill="#5cbf6a"/>` + tree(120, 1260, 1, "#3f9d57") + tree(960, 1250, 1.2, "#348a4c") +
        `<path d="M420 1920Q500 1500 640 1280L700 1280Q640 1520 800 1920Z" fill="#e8d9b0"/>` +
        rects([[740, 1190, 200, 24, "#8b5e3c"], [740, 1130, 200, 18, "#8b5e3c"], [750, 1214, 14, 70, "#5e3f26"], [916, 1214, 14, 70, "#5e3f26"]]) +
        Array.from({ length: 40 }, () => `<circle cx="${Math.round(r() * W)}" cy="${Math.round(1330 + r() * 560)}" r="${6 + Math.round(r() * 4)}" fill="${["#ff6b9d", "#ffd166", "#fff", "#c77dff"][Math.floor(r() * 4)]}"/>`).join(""),
      glow: "",
    }),
  };

  function build(place, p, seed) {
    const r = rng(seed);
    const sc = SCENES[place](p, r);
    const stars = Array.from({ length: 45 }, () => `<circle cx="${Math.round(r() * W)}" cy="${Math.round(r() * 1000)}" r="${(1 + r() * 2.4).toFixed(1)}"/>`).join("");
    const cloud = (n) => `<g id="${p}c${n}"><ellipse rx="120" ry="45"/><ellipse cx="-70" cy="15" rx="80" ry="35"/><ellipse cx="75" cy="20" rx="90" ry="35"/></g>`;
    const streaks = Array.from({ length: 90 }, () => { const x = Math.round(r() * (W + 100)), y = Math.round(r() * (H - 60)); return `<line x1="${x}" y1="${y}" x2="${x - 12}" y2="${y + 50}" stroke-width="${(2 + r() * 2.5).toFixed(1)}"/>`; }).join("");
    const flakes = Array.from({ length: 70 }, () => `<circle cx="${Math.round(r() * (W + 60))}" cy="${Math.round(r() * (H - 20))}" r="${(3 + r() * 5).toFixed(1)}"/>`).join("");
    return `<svg xmlns="http://www.w3.org/2000/svg" width="100%" height="100%" viewBox="0 0 ${W} ${H}" preserveAspectRatio="xMidYMid slice" style="display:block">` +
      `<defs><linearGradient id="${p}sk" x1="0" y1="0" x2="0" y2="1"><stop id="${p}sk0" offset="0" stop-color="#4fa8ff"/><stop id="${p}sk1" offset="1" stop-color="#cdeaff"/></linearGradient>` +
      `<radialGradient id="${p}glg"><stop offset="0" stop-color="#ffe2a8" stop-opacity=".9"/><stop offset="1" stop-color="#ffe2a8" stop-opacity="0"/></radialGradient>` +
      `<g id="${p}sky"><rect width="${W}" height="1300" fill="url(#${p}sk)"/><g id="${p}stars" fill="#fff" opacity="0">${stars}</g>` +
      `<circle id="${p}sung" cx="800" cy="370" r="130" opacity=".3"/><circle id="${p}sun" cx="800" cy="370" r="70"/><circle id="${p}moon" cx="300" cy="330" r="55" fill="#f4f1e0" opacity="0"/>` +
      `<g id="${p}clouds">${[0, 1, 2, 3].map(cloud).join("")}</g></g>${sc.defs}</defs>` +
      `<g id="${p}scene">${sc.body}</g>` +
      `<rect id="${p}dim" width="${W}" height="${H}" fill="#0a1030" opacity="0"/>` +
      `<g id="${p}glow" opacity="0">${sc.glow}</g>` +
      `<rect id="${p}wx" width="${W}" height="${H}" fill="#4a5a73" opacity="0"/>` +
      `<g id="${p}rain" opacity="0" stroke="#cfe3ff"><g id="${p}rA">${streaks}</g><g id="${p}rB">${streaks}</g></g>` +
      `<g id="${p}snow" opacity="0" fill="#fff"><g id="${p}sA">${flakes}</g><g id="${p}sB">${flakes}</g></g></svg>`;
  }

  const CL = [[100, 260, 14, 1], [500, 420, 9, 1.3], [800, 150, 20, 0.8], [300, 520, 11, 1.1]];

  function world(el, t, o = {}) {
    const place = PLACES.includes(o.place) ? o.place : "park";
    let m = made.get(el);
    if (!m || m.place !== place || m.seed !== (o.seed || 7)) {
      const p = "w" + (++uid) + "_";
      el.style.overflow = "hidden";
      el.innerHTML = build(place, p, o.seed || 7);
      m = { place, p, seed: o.seed || 7, n: {} };
      made.set(el, m);
    }
    const g = (id) => (id in m.n ? m.n[id] : (m.n[id] = el.querySelector("#" + m.p + id)));
    const set = (id, a, v) => { const n = g(id); if (n) n.setAttribute(a, v); };

    const at = o.at || 0, dur = o.dur || 6, pr = clamp((t - at) / dur);
    const tm = o.time === undefined ? "day" : o.time;
    let k = 1, warm = 0;
    if (typeof tm === "number") k = clamp(tm);
    else if (tm === "night") k = 0;
    else if (tm === "sunrise") { k = ease(pr); warm = Math.sin(Math.PI * pr); }
    else if (tm === "sunset") { k = 1 - ease(pr); warm = Math.sin(Math.PI * pr); }
    const wt = o.weather || "none";
    const wk = wt === "none" ? 0 : clamp((t - (o.weatherAt || 0)) / 1);
    const rainK = wt === "rain" || wt === "storm" ? wk : 0, snowK = wt === "snow" ? wk : 0, bad = clamp(rainK + snowK * 0.6);

    let top = mix("#0b1030", "#4fa8ff", k), bot = mix("#27306b", "#cdeaff", k);
    top = mix(top, "#7a5fc0", warm * 0.45); bot = mix(bot, "#ff9a62", warm * 0.85);
    top = mix(top, mix("#2a3140", "#6b7686", k), bad * 0.6); bot = mix(bot, mix("#3a4150", "#9aa5b5", k), bad * 0.6);
    set("sk0", "stop-color", top); set("sk1", "stop-color", bot);

    const sunUp = clamp(k * 8) * (1 - bad * 0.85), sy = 1260 - 890 * ease(clamp((k - 0.05) / 0.95));
    const sc = mix("#fff3b0", "#ff8f4d", warm);
    set("sun", "cy", sy); set("sung", "cy", sy); set("sun", "fill", sc); set("sung", "fill", sc);
    set("sun", "opacity", sunUp); set("sung", "opacity", 0.3 * sunUp);
    set("moon", "opacity", clamp(1 - k * 1.6) * (1 - bad * 0.7));
    set("stars", "opacity", clamp(1 - k * 1.6) * (1 - bad));
    set("clouds", "fill", mix(mix(mix("#3a4262", "#ffffff", k), "#8f99a8", bad * 0.7), "#ffc9a0", warm * 0.5));
    CL.forEach(([x0, y, v, s], i) => set("c" + i, "transform", `translate(${(((x0 + t * v) % 1500) + 1500) % 1500 - 300} ${y}) scale(${s})`));

    set("dim", "opacity", 0.5 * (1 - k) + rainK * 0.1 + (wt === "storm" ? 0.1 : 0));
    set("glow", "opacity", clamp((1 - k) * 1.2) * 0.9);
    set("wx", "opacity", bad * 0.25);
    const wn = el.querySelectorAll("." + m.p + "wins");
    const wf = mix("#d6e6ff", "#ffd166", 1 - k);
    for (let i = 0; i < wn.length; i++) wn[i].setAttribute("fill", wf);

    const rs = (wt === "storm" ? 1900 : 1500), ty = (t * rs) % H;
    set("rain", "opacity", 0.6 * rainK); set("rA", "transform", `translate(0 ${ty})`); set("rB", "transform", `translate(0 ${ty - H})`);
    const sy2 = (t * 150) % H, sx = Math.sin(t * 0.8) * 28;
    set("snow", "opacity", 0.9 * snowK); set("sA", "transform", `translate(${sx} ${sy2})`); set("sB", "transform", `translate(${sx} ${sy2 - H})`);

    set("dash", "transform", `translate(${-((t * 140) % 180)} 0)`);
    set("car", "transform", o.cars === false ? "translate(-900 1560)" : `translate(${((t * 260 + 200) % 1700) - 350} 1560)`);
    set("ch1", "transform", `rotate(${t * 3 + 40} 540 140)`); set("ch2", "transform", `rotate(${t * 36} 540 140)`);
  }
  FX.world = world;
  FX.world.places = PLACES;
})();
