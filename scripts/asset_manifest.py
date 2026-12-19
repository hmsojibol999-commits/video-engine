"""Asset manifest check (task 38). Planning/QC only: it does not download or render by itself.

A manifest is a JSON list. Each asset:
  {"name": "bg.png", "scene": 1, "source": "https://... | procedural | local:path | make_image",
   "license": "CC0", "attribution": "", "fallback": "FX.world park", "file": "optional local path"}

validate(items) -> {"ok": bool, "errors": [...], "warnings": [...]}
  errors: missing name/source/license, licence not free, duplicate name, duplicate source url,
          non-https url, no fallback for a downloaded asset, file missing / hash mismatch
  warnings: attribution missing where the licence needs it, make_image (not reproducible)
fill_hashes(items, base) adds sha256 for existing local files. CLI: python scripts/asset_manifest.py manifest.json [--hash]
"""
import hashlib, json, os, sys

FREE = {"cc0", "pdm", "public domain", "mit", "apache-2.0", "isc", "cc-by", "cc-by-4.0", "cc-by-3.0", "ofl", "pixabay", "procedural", "code-made", "own"}
NEEDS_CREDIT = {"cc-by", "cc-by-4.0", "cc-by-3.0"}
NO_DOWNLOAD = ("procedural", "make_image")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def inside(base, f):
    """True when file f (relative) stays inside the manifest folder."""
    root = os.path.realpath(base)
    p = os.path.realpath(os.path.join(base, f))
    return not os.path.isabs(f) and (p == root or p.startswith(root + os.sep))


def validate(items, base="."):
    errors, warnings = [], []
    if not isinstance(items, list) or not items:
        return {"ok": False, "errors": ["manifest must be a non-empty list"], "warnings": []}
    names, urls = set(), set()
    for i, a in enumerate(items):
        if not isinstance(a, dict):
            errors.append(f"#{i}: not an object")
            continue
        name = str(a.get("name") or "").strip()
        src = str(a.get("source") or "").strip()
        lic = str(a.get("license") or "").strip().lower()
        tag = name or f"#{i}"
        if not name:
            errors.append(f"#{i}: name missing")
        elif name in names:
            errors.append(f"{tag}: duplicate name")
        names.add(name)
        if not src:
            errors.append(f"{tag}: source missing")
        if not lic:
            errors.append(f"{tag}: license missing")
        elif lic not in FREE:
            errors.append(f"{tag}: license '{lic}' is not on the free list")
        if lic in NEEDS_CREDIT and not str(a.get("attribution") or "").strip():
            warnings.append(f"{tag}: license {lic} needs attribution, none given")
        if src.lower().startswith("http") or "://" in src:
            if not src.lower().startswith("https://"):
                errors.append(f"{tag}: url must be https")
            if src in urls:
                errors.append(f"{tag}: same source url as another asset")
            urls.add(src)
            if not str(a.get("fallback") or "").strip():
                errors.append(f"{tag}: downloaded asset needs a fallback (procedural or other)")
        if src == "make_image":
            warnings.append(f"{tag}: make_image cannot be repeated exactly; keep the url")
        f = a.get("file")
        if f:
            p = os.path.join(base, f)
            if not inside(base, str(f)):
                errors.append(f"{tag}: file '{f}' is outside the manifest folder")
            elif not os.path.isfile(p):
                errors.append(f"{tag}: file '{f}' missing")
            elif os.path.getsize(p) == 0:
                errors.append(f"{tag}: file '{f}' is empty")
            elif a.get("sha256") and sha256_file(p) != a["sha256"]:
                errors.append(f"{tag}: sha256 does not match")
    return {"ok": not errors, "errors": errors, "warnings": warnings}


def fill_hashes(items, base="."):
    for a in items:
        f = a.get("file")
        if f and inside(base, str(f)) and os.path.isfile(os.path.join(base, f)):
            a["sha256"] = sha256_file(os.path.join(base, f))
    return items


if __name__ == "__main__":
    path = sys.argv[1]
    items = json.load(open(path, encoding="utf-8"))
    base = os.path.dirname(os.path.abspath(path))
    if "--hash" in sys.argv:
        items = fill_hashes(items, base)
        json.dump(items, open(path, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    r = validate(items, base)
    print(json.dumps(r, indent=1, ensure_ascii=False))
    sys.exit(0 if r["ok"] else 1)
