"""Task 43: asset downloads never follow a redirect away from https. Run: python3 scripts/test_download_guard.py"""
import pathlib
import sys
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import render_html as rh

guard = rh.HttpsOnlyRedirect()
request = urllib.request.Request("https://example.com/a.png")

for bad in ("http://169.254.169.254/x", "file:///etc/passwd", "ftp://example.com/a"):
    try:
        guard.redirect_request(request, None, 302, "Found", {}, bad)
    except SystemExit:
        continue
    raise AssertionError(f"redirect was allowed: {bad}")

assert guard.redirect_request(request, None, 302, "Found", {}, "https://example.org/b.png") is not None

try:
    rh.download("http://example.com/a.png", pathlib.Path("never"))
except SystemExit:
    pass
else:
    raise AssertionError("http url was allowed")

print("ALL PASS")
