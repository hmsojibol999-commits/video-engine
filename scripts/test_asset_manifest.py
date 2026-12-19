import os, sys, tempfile
sys.path.insert(0, os.path.dirname(__file__))
from asset_manifest import validate, fill_hashes

fails = 0


def check(label, cond):
    global fails
    print(("PASS " if cond else "FAIL ") + label)
    if not cond:
        fails += 1


good = [
    {"name": "bg.svg", "source": "procedural", "license": "procedural"},
    {"name": "icon.svg", "source": "https://api.iconify.design/mdi/home.svg", "license": "MIT", "fallback": "procedural circle"},
]
check("good manifest ok", validate(good)["ok"])
check("empty refused", not validate([])["ok"])
check("missing license", not validate([{"name": "a", "source": "procedural"}])["ok"])
check("non-free license", not validate([{"name": "a", "source": "procedural", "license": "all rights reserved"}])["ok"])
check("duplicate name", not validate(good + [good[0]])["ok"])
dup = good + [{"name": "icon2.svg", "source": good[1]["source"], "license": "MIT", "fallback": "x"}]
check("duplicate url", not validate(dup)["ok"])
check("http url refused", not validate([{"name": "a", "source": "http://x.com/a.png", "license": "cc0", "fallback": "x"}])["ok"])
check("url without fallback refused", not validate([{"name": "a", "source": "https://x.com/a.png", "license": "cc0"}])["ok"])
check("ftp url refused", not validate([{"name": "a", "source": "ftp://x.com/a.png", "license": "cc0", "fallback": "x"}])["ok"])
check("HTTP upper-case url refused", not validate([{"name": "a", "source": "HTTP://x.com/a.png", "license": "cc0", "fallback": "x"}])["ok"])
check("HTTPS upper-case url ok", validate([{"name": "a", "source": "HTTPS://x.com/a.png", "license": "cc0", "fallback": "x"}])["ok"])
r = validate([{"name": "a", "source": "https://x.com/a.png", "license": "CC-BY", "fallback": "x"}])
check("cc-by without credit = warning, not error", r["ok"] and len(r["warnings"]) == 1)
r = validate([{"name": "a", "source": "make_image", "license": "own"}])
check("make_image warns", r["ok"] and len(r["warnings"]) == 1)
with tempfile.TemporaryDirectory() as d:
    open(os.path.join(d, "f.bin"), "wb").write(b"hello")
    open(os.path.join(d, "e.bin"), "wb").close()
    m = [{"name": "f", "source": "local:f.bin", "license": "own", "file": "f.bin"}]
    check("local file ok", validate(m, d)["ok"])
    fill_hashes(m, d)
    check("hash filled (64 hex)", len(m[0]["sha256"]) == 64)
    check("hash matches", validate(m, d)["ok"])
    m[0]["sha256"] = "0" * 64
    check("hash mismatch caught", not validate(m, d)["ok"])
    check("missing file caught", not validate([{"name": "g", "source": "local:g", "license": "own", "file": "g.bin"}], d)["ok"])
    check("empty file caught", not validate([{"name": "e", "source": "local:e", "license": "own", "file": "e.bin"}], d)["ok"])
    r = validate([{"name": "p", "source": "local:p", "license": "own", "file": "../outside.bin"}], d)
    check("path leaving the folder refused", not r["ok"] and any("outside" in e for e in r["errors"]))
    r = validate([{"name": "q", "source": "local:q", "license": "own", "file": os.path.join(d, "f.bin")}], d)
    check("absolute path refused", not r["ok"] and any("outside" in e for e in r["errors"]))
print("ALL PASS" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
