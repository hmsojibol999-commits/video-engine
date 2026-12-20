#!/usr/bin/env bash
# Upload phone files as a PRIVATE draft release of video_generator (project video-editor-engine, task 2).
# Run it in Termux:  bash termux_upload.sh clip.mp4 photo.jpg
# It prints MEDIA_ID=media-... : tell Claude that id. Draft release assets are not visible to anonymous users.
# Token: GH_TOKEN or GITHUB_TOKEN, else the one in ~/.git-credentials. Needs only curl.
set -eu
REPO="${MEDIA_REPO:-hmsojibol999-commits/control-center}"
token="${GH_TOKEN:-${GITHUB_TOKEN:-}}"
if [ -z "$token" ] && [ -f "$HOME/.git-credentials" ]; then
  token=$(sed -n 's#^https://[^:]*:\([^@]*\)@github.com.*#\1#p' "$HOME/.git-credentials" | head -n 1)
fi
[ -n "$token" ] || { echo "No token found. Set GH_TOKEN (export GH_TOKEN=...) and run again."; exit 1; }
[ "$#" -gt 0 ] || { echo "usage: termux_upload.sh FILE [FILE ...]"; exit 1; }
for f in "$@"; do [ -f "$f" ] || { echo "not a file: $f"; exit 1; }; done

ID="media-$(date +%y%m%d)-$(head -c 6 /dev/urandom | od -An -tx1 | tr -d ' \n')"
body=$(printf '{"tag_name":"%s","name":"%s","draft":true,"body":"user media, private draft, deleted after the edit"}' "$ID" "$ID")
resp=$(curl -fsS -X POST -H "Authorization: Bearer $token" -H "Accept: application/vnd.github+json" -d "$body" "https://api.github.com/repos/$REPO/releases")
rid=$(printf '%s' "$resp" | grep -m1 '^  "id":' | tr -dc 0-9)
[ -n "$rid" ] || { echo "Could not create the draft release."; exit 1; }

for f in "$@"; do
  name=$(basename "$f" | tr -c 'A-Za-z0-9._\n-' '_')
  echo "uploading $name ..."
  curl -fS --progress-bar -X POST -T "$f" -H "Authorization: Bearer $token" -H "Accept: application/vnd.github+json" \
    -H "Content-Type: application/octet-stream" "https://uploads.github.com/repos/$REPO/releases/$rid/assets?name=$name" -o /dev/null
done
echo "MEDIA_ID=$ID"
echo "Tell Claude: media $ID"
