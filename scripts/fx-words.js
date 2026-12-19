/* FX.words: use the real spoken word times (VOICE[i].words, output seconds, from forced alignment or edge word marks) without hand-written numbers. Pure reads of window.VOICE (seek-pure). Load after toolbox: <script src="lib/fx-words.js"></script>.
   FX.words(from,to) -> flat list [{text,start,end,line,n}] for voice lines from..to (default all). text is the written word with punctuation when the line's word count matches, else the spoken one. Feed it to FX.kinetic(el,t,FX.words(0,3),{per:3}).
   FX.words.find(pattern,{nth:0,from,to}) -> the word object or null. pattern = string (letters and digits only, case ignored) or RegExp (tested on the written word). nth counts matches from 0.
   FX.words.time(pattern,{nth:0,fallback:0,from,to}) -> start second of that word, or fallback when it is not found (so a missing word never gives NaN). Use it to start a flash, sfx or highlight on a word.
   FX.words.at(t,{from,to}) -> {word,speaking} for the last word started at t (speaking = t is before its end), or null before the first word. Drive a mouth, a highlight or a caption from it.
   Not found or no VOICE (a page opened without the engine): lists are empty and find/at give null, so guard with if(FX.words().length). */
(function () {
  const FX = (window.FX = window.FX || {});
  const voice = () => (Array.isArray(window.VOICE) ? window.VOICE : []);
  const norm = (s) => String(s == null ? "" : s).toLowerCase().replace(/[^\p{L}\p{N}]+/gu, "");
  function lineWords(i) {
    const v = voice()[i];
    if (!v || !Array.isArray(v.words)) return [];
    const written = String(v.text || "").split(/\s+/).filter(Boolean);
    const same = written.length === v.words.length;
    return v.words.map((w, n) => ({ text: same ? written[n] : String(w.text), start: Number(w.start), end: Number(w.end), line: i, n }));
  }
  function words(from, to) {
    const V = voice();
    const a = Math.max(0, from == null ? 0 : from), b = Math.min(V.length - 1, to == null ? V.length - 1 : to);
    const out = [];
    for (let i = a; i <= b; i++) out.push(...lineWords(i));
    return out;
  }
  words.find = function (pattern, o = {}) {
    const nth = Math.max(0, o.nth | 0);
    let seen = 0;
    for (const w of words(o.from, o.to)) {
      const hit = pattern instanceof RegExp ? pattern.test(w.text) : norm(w.text) === norm(pattern);
      if (pattern instanceof RegExp) pattern.lastIndex = 0;
      if (hit && seen++ === nth) return w;
    }
    return null;
  };
  words.time = function (pattern, o = {}) {
    const w = words.find(pattern, o);
    return w ? w.start : Number(o.fallback) || 0;
  };
  words.at = function (t, o = {}) {
    let last = null;
    for (const w of words(o.from, o.to)) { if (t >= w.start) last = w; }
    return last ? { word: last, speaking: t < last.end } : null;
  };
  FX.words = words;
})();
