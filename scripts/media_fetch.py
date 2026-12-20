#!/usr/bin/env python3
"""User media stored as DRAFT release assets (project video-editor-engine).

Usage:
  media_fetch.py list                       media drafts: id, files, age in days
  media_fetch.py get MEDIA_ID DIR           download the media files of that draft (files named result-* are skipped)
  media_fetch.py put MEDIA_ID FILE [FILE..] add or replace files in that draft (results of the editing jobs)
  media_fetch.py create MEDIA_ID            make a new empty draft with that id (used by the import job)
  media_fetch.py share MEDIA_ID NAME TAG    copy one result mp4 into a new PUBLIC release TAG (share-...), print the link
  media_fetch.py cat MEDIA_ID NAME          print one small text file of the draft (max 300 KB)
  media_fetch.py delete MEDIA_ID            delete that draft (do this when the edit is finished)
  media_fetch.py prune DAYS                 delete media drafts older than DAYS days
Needs GH_TOKEN with contents: write (a read-only token cannot see drafts: tested 2026-12-13) and GITHUB_REPOSITORY.
Only draft releases whose tag starts with 'media-' are ever touched; 'share' also makes a public share- release.
"""
import datetime
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = os.environ.get("GITHUB_REPOSITORY", "hmsojibol999-commits/control-center")
TOKEN = os.environ.get("GH_TOKEN", "")
API = "https://api.github.com"


def curl(args, accept="application/vnd.github+json"):
    if not TOKEN:
        sys.exit("GH_TOKEN is not set")
    cmd = ["curl", "-fsSL", "-H", f"Authorization: Bearer {TOKEN}", "-H", f"Accept: {accept}"] + args
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode:
        sys.exit("GitHub request failed: " + r.stderr.decode(errors="replace")[:200])
    return r.stdout


def media_releases(drafts_only=False):
    found, page = [], 1
    while True:
        batch = json.loads(curl([f"{API}/repos/{REPO}/releases?per_page=100&page={page}"]))
        found += [r for r in batch if (r.get("draft") or not drafts_only) and str(r.get("tag_name", "")).startswith("media-")]
        if len(batch) < 100:
            return found
        page += 1


def media_drafts():  # prune uses only these: a published release is never deleted by script
    return media_releases(True)


def age_days(release):
    made = datetime.datetime.fromisoformat(release["created_at"].replace("Z", "+00:00"))
    return (datetime.datetime.now(datetime.timezone.utc) - made).total_seconds() / 86400


def find(media_id):
    if not re.fullmatch(r"media-[0-9a-z-]{4,40}", media_id):
        sys.exit("bad media id")
    matches = [r for r in media_releases() if r["tag_name"] == media_id]
    if len(matches) > 1:
        sys.exit(f"{len(matches)} releases share the tag {media_id}: delete the extra one on the GitHub releases page")
    if not matches:
        sys.exit(f"no media release {media_id} (deleted? wrong id?)")
    return matches[0]


def download(asset, target):
    curl(["-o", str(target), f"{API}/repos/{REPO}/releases/assets/{asset['id']}"], accept="application/octet-stream")


def upload(release, path):
    path = Path(path)
    name = re.sub(r"[^A-Za-z0-9._-]", "_", path.name)
    if path.stat().st_size >= 2**31:  # GitHub's limit per release file
        sys.exit(f"{name} is {path.stat().st_size / 1e9:.2f} GB, over the 2 GiB limit: render a shorter part")
    for asset in release["assets"]:
        if asset["name"] == name:  # replace, GitHub refuses duplicate names
            curl(["-X", "DELETE", f"{API}/repos/{REPO}/releases/assets/{asset['id']}"])
    curl(["-X", "POST", "-T", str(path), "-H", "Content-Type: application/octet-stream", "-o", "/dev/null",
          f"https://uploads.github.com/repos/{REPO}/releases/{release['id']}/assets?name={name}"])
    return name


def share(media_id, name, tag):
    if not re.fullmatch(r"share-[a-f0-9]{16}", tag):
        sys.exit("bad share tag")
    asset = next((a for a in find(media_id)["assets"] if a["name"] == name), None)
    if not asset:
        sys.exit(f"no file {name} in {media_id}")
    public = re.sub(r"^result-[a-f0-9]{32}-", "", name)
    with tempfile.TemporaryDirectory() as tmp:
        local = Path(tmp) / public
        download(asset, local)
        body = json.dumps({"tag_name": tag, "name": tag, "draft": True, "body": "shared video (public), made by edit_media share"})
        release = json.loads(curl(["-X", "POST", "-d", body, f"{API}/repos/{REPO}/releases"]))
        url = f"{API}/repos/{REPO}/releases/{release['id']}"
        try:
            upload(release, local)
            done = json.loads(curl(["-X", "PATCH", "-d", json.dumps({"draft": False, "make_latest": "false"}), url]))
        except BaseException:
            curl(["-X", "DELETE", url])  # never leave a half-made share behind
            raise
    print(done["assets"][0]["browser_download_url"])


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "list":
        drafts = media_releases()
        for r in drafts:
            files = ", ".join(f"{a['name']} ({a['size'] / 1e6:.1f} MB)" for a in r["assets"])
            print(f"{r['tag_name']}: {files or 'no files'}; {age_days(r):.1f} days old{'' if r.get('draft') else ' [PUBLISHED: public]'}")
        if not drafts:
            print("no media drafts")
    elif cmd == "get" and len(sys.argv) == 4:
        release, out = find(sys.argv[2]), Path(sys.argv[3])
        out.mkdir(parents=True, exist_ok=True)
        got = 0
        for asset in release["assets"]:
            name = Path(asset["name"]).name
            if name.startswith("result-"):
                continue
            download(asset, out / name)
            got += 1
            print(f"got {name} ({(out / name).stat().st_size} bytes)")
        if not got:
            sys.exit("the draft has no media files")
    elif cmd == "put" and len(sys.argv) >= 4:
        release = find(sys.argv[2])
        for path in sys.argv[3:]:
            print(f"put {upload(release, path)}")
            release = find(sys.argv[2])  # asset list changed
    elif cmd == "create" and len(sys.argv) == 3:
        mid = sys.argv[2]
        if not re.fullmatch(r"media-[0-9a-z-]{4,40}", mid):
            sys.exit("bad media id")
        if any(r["tag_name"] == mid for r in media_releases()):
            sys.exit(f"draft {mid} already exists")
        body = json.dumps({"tag_name": mid, "name": mid, "draft": True, "body": "user media, private draft, deleted after the edit"})
        curl(["-X", "POST", "-d", body, f"{API}/repos/{REPO}/releases"])
        for _ in range(10):  # the release list can lag behind a new draft (seen 2026-12-14: 'no draft' right after create)
            if any(r["tag_name"] == mid for r in media_drafts()):
                break
            time.sleep(3)
        else:
            sys.exit(f"draft {mid} was created but is not listed after 30 s")
        print(f"created {mid}")
    elif cmd == "share" and len(sys.argv) == 5:
        share(*sys.argv[2:5])
    elif cmd == "cat" and len(sys.argv) == 4:
        release = find(sys.argv[2])
        for asset in release["assets"]:
            if asset["name"] == sys.argv[3]:
                if asset["size"] > 300_000:
                    sys.exit("file is too big to print")
                sys.stdout.write(curl([f"{API}/repos/{REPO}/releases/assets/{asset['id']}"], accept="application/octet-stream").decode(errors="replace"))
                return
        sys.exit(f"no file {sys.argv[3]} in {sys.argv[2]}")
    elif cmd == "delete" and len(sys.argv) == 3:
        release = find(sys.argv[2])
        if not release.get("draft"):
            sys.exit(f"{release['tag_name']} is a published release: delete it on the GitHub releases page")
        curl(["-X", "DELETE", f"{API}/repos/{REPO}/releases/{release['id']}"])
        print(f"deleted {release['tag_name']}")
    elif cmd == "prune" and len(sys.argv) == 3:
        limit, count = float(sys.argv[2]), 0
        for r in media_drafts():
            if age_days(r) > limit:
                curl(["-X", "DELETE", f"{API}/repos/{REPO}/releases/{r['id']}"])
                count += 1
        print(f"pruned {count} drafts older than {limit} days")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
