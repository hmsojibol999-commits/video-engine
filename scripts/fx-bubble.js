/* FX.bubble: speech bubble with words that appear one by one, as a pure function of t. Load: <script src="lib/fx-bubble.js"></script>.
   FX.bubble(el, t, text, {at:0, wps:3.2, times:[s,...], side:'left'|'right', color:'#fff', ink:'#14172b', hi:'#ef4444', size:56,
     mark:'x'|'tick', markAt:s, border:null})
   text: words in [[double brackets]] are drawn in the hi colour. times: one start time per word (for example from the voice timings);
   without it words come at wps words per second from `at`. mark 'x' turns the bubble red with a strike line, 'tick' turns it green.
   el: position:absolute box with a width; the bubble sits on the bottom edge (tail points down to the speaker). */
(() => {
  const made = new WeakMap();
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  const back = (x) => { const c = 1.70158; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); };
  const esc = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;");
  function bubbleFx(el, t, text, o = {}) {
    const at = o.at || 0, wps = o.wps || 3.2;
    let m = made.get(el);
    if (!m) {
      const words = [];
      String(text).split(/(\[\[.*?\]\])/).forEach((part) => {
        const hi = /^\[\[.*\]\]$/.test(part), s = hi ? part.slice(2, -2) : part;
        s.split(/\s+/).filter(Boolean).forEach((w) => words.push({ w, hi }));
      });
      const hiC = o.hi || "#ef4444", ink = o.ink || "#14172b", size = o.size || 56;
      const tailX = o.side === "right" ? "right:70px" : "left:70px";
      el.innerHTML = `<div class="bb" style="position:absolute;left:0;right:0;bottom:26px;box-sizing:border-box;background:${o.color || "#fff"};color:${ink};border:8px solid transparent;border-radius:44px;padding:26px 36px;font:800 ${size}px/1.2 Inter,Montserrat,sans-serif;text-align:center;box-shadow:0 10px 30px rgba(0,0,0,.35)">` +
        words.map((x) => `<span class="w" style="visibility:hidden;${x.hi ? "color:" + hiC : ""}">${esc(x.w)}</span>`).join(" ") +
        `<div class="tl" style="position:absolute;${tailX};bottom:-30px;width:44px;height:44px;background:${o.color || "#fff"};transform:rotate(45deg);border:8px solid transparent;border-top:0;border-left:0;box-sizing:border-box"></div>` +
        `<div class="mk" style="position:absolute;right:-28px;top:-38px;width:92px;height:92px;border-radius:50%;display:none;align-items:center;justify-content:center;font:900 60px/1 Inter,sans-serif;color:#fff"></div></div>`;
      m = { bb: el.querySelector(".bb"), tl: el.querySelector(".tl"), mk: el.querySelector(".mk"), ws: Array.from(el.querySelectorAll(".w")), n: words.length };
      made.set(el, m);
    }
    if (t < at) { el.style.visibility = "hidden"; m.ws.forEach((w) => { w.style.visibility = "hidden"; }); m.mk.style.display = "none"; return 0; }
    el.style.visibility = "visible";
    const shown = o.times ? o.times.filter((x) => x <= t).length : Math.min(m.n, Math.floor((t - at) * wps) + 1);
    m.ws.forEach((w, i) => { w.style.visibility = i < shown ? "visible" : "hidden"; });
    const k = clamp((t - at) / 0.3, 0, 1), s = back(k);
    el.style.transformOrigin = o.side === "right" ? "85% 100%" : "15% 100%";
    el.style.transform = `scale(${s.toFixed(4)})`;
    el.style.opacity = Math.min(1, k * 3).toFixed(3);
    // mark: tick / x badge pops, border colour, strike line on x
    const mkAt = o.markAt == null ? Infinity : o.markAt, mk = o.mark;
    const col = mk === "tick" ? "#22c55e" : "#ef4444";
    const on = mk && t >= mkAt;
    const border = on ? col : (o.border || "transparent");
    m.bb.style.borderColor = border;
    m.tl.style.borderColor = border;
    m.tl.style.borderTop = "0"; m.tl.style.borderLeft = "0";
    m.ws.forEach((w) => { w.style.textDecoration = on && mk === "x" && t >= mkAt + 0.25 ? "line-through" : "none"; w.style.textDecorationThickness = "6px"; });
    if (on) {
      const kk = clamp((t - mkAt) / 0.3, 0, 1);
      m.mk.style.display = "flex"; m.mk.style.background = col; m.mk.textContent = mk === "tick" ? "\u2713" : "\u2717";
      m.mk.style.transform = `scale(${back(kk).toFixed(4)})`;
    } else m.mk.style.display = "none";
    return shown / m.n;
  }
  window.FX = window.FX || {};
  window.FX.bubble = bubbleFx;
})();
