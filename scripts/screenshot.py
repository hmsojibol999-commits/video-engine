"""Take one screenshot of a URL or a repo HTML file (env SHOT_PAYLOAD, JSON) -> out/shot.jpg and out/report.txt."""
import functools
import http.server
import json
import os
import sys
import threading
from pathlib import Path
from urllib.parse import quote

from playwright.sync_api import sync_playwright

import shot_voice

MAX_HEIGHT = 6000
GL_ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def serve(root):
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(root)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_address[1]}/"


def main():
    spec = json.loads(os.environ["SHOT_PAYLOAD"])
    out = Path("out")
    out.mkdir(exist_ok=True)
    url = spec.get("url") or ""
    if spec.get("path"):
        root = Path(os.environ.get("SITE_DIR", ".")).resolve()
        page_file = (root / spec["path"]).resolve()
        if not page_file.is_relative_to(root) or not page_file.is_file():
            sys.exit(f"File not found in the repo: {spec['path']}")
        url = serve(root) + quote(page_file.relative_to(root).as_posix())
    if not url.startswith(("https://", "http://")):
        sys.exit("Give an http(s) url or a repo path")

    width = min(max(int(spec.get("width") or 1280), 200), 2160)
    height = min(max(int(spec.get("height") or 720), 200), 3840)
    wait_ms = spec.get("wait_ms")
    wait_ms = min(max(int(2000 if wait_ms is None else wait_ms), 0), 30000)
    problems = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=GL_ARGS)
        page = browser.new_page(viewport={"width": width, "height": height})
        voice_note = None
        if spec.get("path"):
            html = page_file.read_text(encoding="utf-8", errors="replace")
            if shot_voice.is_video_page(html):
                voice_note = shot_voice.NOTE
                lib_files = shot_voice.libs()
                origin = url[: url.index("/", 8) + 1]
                body = shot_voice.inject(html, origin, gsap="lib/gsap.js" in lib_files)

                def handle(route):
                    req = route.request.url.split("#")[0]
                    if req == url:
                        route.fulfill(body=body, content_type="text/html; charset=utf-8")
                        return
                    name = req[len(origin):].split("?")[0]
                    if req.startswith(origin) and name in lib_files:
                        route.fulfill(path=str(lib_files[name]), content_type="application/javascript")
                    else:
                        route.continue_()

                page.route("**/*", handle)
        page.on("console", lambda m: problems.append(f"console.{m.type}: {m.text}") if m.type in ("error", "warning") else None)
        page.on("pageerror", lambda e: problems.append(f"page error: {e}"))
        page.on("requestfailed", lambda r: problems.append(f"request failed: {r.url}"))
        response = page.goto(url, wait_until="load", timeout=60000)
        if spec.get("time") is not None:
            page.evaluate("t => window.seek && window.seek(t)", float(spec["time"]))
        page.wait_for_timeout(wait_ms)
        full = bool(spec.get("full_page"))
        options = {"path": str(out / "shot.jpg"), "type": "jpeg", "quality": 80}
        if full:
            total = page.evaluate("document.documentElement.scrollHeight")
            options.update(full_page=True, clip={"x": 0, "y": 0, "width": width, "height": min(max(total, height), MAX_HEIGHT)})
        page.screenshot(**options)
        lines = [f"status={response.status if response else '?'} size={width}x{height} full_page={full} title={page.title()[:120]}"]
        if voice_note:
            lines.append(voice_note)
        lines += [line[:300] for line in problems[:20]] or ["no console errors"]
        browser.close()
    (out / "report.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
