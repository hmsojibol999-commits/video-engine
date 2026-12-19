"""Script coverage + placeholder check (task 40). Planning/QC only, pure functions.

coverage(script, spoken, shown) -> {"missing": [sentence...], "spoken_only": n, "total": n}
  A sentence is covered when at least COVER of its words appear in the narration text or in the text shown on screen.
placeholders(texts) -> [(text, why)]  lorem ipsum, TODO, undefined, NaN, [object Object], null, {{x}}, 'test', 'xxx', 'debug'
CLI: python scripts/script_check.py script.txt narration.txt [shown.txt]
"""
import re, sys

COVER = 0.8
PLACEHOLDER = [
    (r"lorem|ipsum|dolor sit", "lorem ipsum"),
    (r"\bTODO\b|\bFIXME\b|\bTBD\b", "TODO/TBD"),
    (r"\bundefined\b|\bNaN\b|\[object \w+\]|\bnull\b", "code value shown as text"),
    (r"\{\{.*?\}\}|\$\{.*?\}|<%.*?%>", "template tag not filled"),
    (r"^\s*(test|testing|xxx+|asdf+|debug|placeholder|sample text|your text here)\s*[.!]?\s*$", "placeholder word"),
]


def words(text):
    return re.findall(r"[\w']+", str(text).lower())


def sentences(script):
    parts = re.split(r"(?<=[.!?\u0964\u061F])\s+|\n+", str(script).strip())
    return [p.strip() for p in parts if len(words(p)) >= 1]


def coverage(script, spoken="", shown=""):
    script, spoken, shown = script or "", spoken or "", shown or ""
    pool = set(words(spoken)) | set(words(shown))
    spoken_set = set(words(spoken))
    missing, total, spoken_only = [], 0, 0
    for s in sentences(script):
        w = words(s)
        total += 1
        hit = sum(1 for x in w if x in pool) / len(w)
        if hit < COVER:
            missing.append(s)
        elif all(x in spoken_set for x in w):
            spoken_only += 1
    return {"missing": missing, "spoken_only": spoken_only, "total": total}


def placeholders(texts):
    found, seen = [], set()
    for t in texts:
        t = str(t)
        for pat, why in PLACEHOLDER:
            if re.search(pat, t, re.IGNORECASE if why != "code value shown as text" else 0) and (t, why) not in seen:
                seen.add((t, why))
                found.append((t, why))
    return found


def report_lines(script, spoken, shown, texts):
    lines = []
    if script:
        c = coverage(script, spoken, shown)
        if c["missing"]:
            lines.append(f"script coverage: {c['total'] - len(c['missing'])}/{c['total']} sentences; MISSING: " + " | ".join(m[:60] for m in c["missing"][:5]))
        else:
            lines.append(f"script coverage: {c['total']}/{c['total']} sentences covered")
    ph = placeholders(texts)
    lines.append("placeholder text: " + ("; ".join(f"'{t[:30]}' ({why})" for t, why in ph[:6]) if ph else "none"))
    return lines


if __name__ == "__main__":
    rd = lambda i: open(sys.argv[i], encoding="utf-8").read() if len(sys.argv) > i else ""
    script, spoken, shown = rd(1), rd(2), rd(3)
    out = report_lines(script, spoken, shown, [l for l in (spoken + "\n" + shown).splitlines() if l.strip()])
    print("\n".join(out))
    sys.exit(1 if any("MISSING" in l or (l.startswith("placeholder") and not l.endswith("none")) for l in out) else 0)
