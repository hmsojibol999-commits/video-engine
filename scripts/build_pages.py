"""Copy projects/ into _site/ for GitHub Pages and write an index of projects if there is none."""
import html
import shutil
from pathlib import Path
from urllib.parse import quote

src, out = Path("projects"), Path("_site")
shutil.rmtree(out, ignore_errors=True)
if src.is_dir():
    shutil.copytree(src, out)
out.mkdir(exist_ok=True)
if not (out / "index.html").exists():
    names = sorted(p.name for p in out.iterdir() if (p / "index.html").is_file())
    items = "".join(f'<li><a href="{quote(n)}/">{html.escape(n)}</a></li>' for n in names)
    (out / "index.html").write_text(
        '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        "<title>Projects</title><style>body{font:18px/2 system-ui;margin:24px}</style>"
        f"<h1>Projects</h1><ul>{items}</ul>\n",
        encoding="utf-8",
    )
