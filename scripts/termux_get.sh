#!/usr/bin/env bash
# Download a file of your private media draft to the phone (project video-editor-engine), e.g. the edited video.
#   bash termux_get.sh MEDIA_ID              lists the files
#   bash termux_get.sh MEDIA_ID FILE_NAME    downloads one (to ~/storage/downloads if it exists, else here)
# One-time in Termux: pkg install jq curl ; termux-setup-storage
# Token: GH_TOKEN or GITHUB_TOKEN, else the one in ~/.git-credentials (same as termux_upload.sh).
set -eu
REPO="${MEDIA_REPO:-hmsojibol999-commits/control-center}"
token="${GH_TOKEN:-${GITHUB_TOKEN:-}}"
if [ -z "$token" ] && [ -f "$HOME/.git-credentials" ]; then
  token=$(sed -n 's#^https://[^:]*:\([^@]*\)@github.com.*#\1#p' "$HOME/.git-credentials" | head -n 1)
fi
[ -n "$token" ] || { echo "No token found. Set GH_TOKEN (export GH_TOKEN=...) and run again."; exit 1; }
command -v jq > /dev/null || { echo "Install jq first: pkg install jq"; exit 1; }
ID="${1:-}"; NAME="${2:-}"
[ -n "$ID" ] || { echo "usage: termux_get.sh MEDIA_ID [FILE_NAME]"; exit 1; }

rel=$(curl -fsS -H "Authorization: Bearer $token" -H "Accept: application/vnd.github+json" "https://api.github.com/repos/$REPO/releases?per_page=100" \
  | jq -c --arg t "$ID" '.[] | select(.draft and .tag_name==$t)' | head -n 1)
[ -n "$rel" ] || { echo "No draft $ID."; exit 1; }
if [ -z "$NAME" ]; then
  echo "$rel" | jq -r '.assets[] | "\(.name)  \(.size / 1000000 | floor) MB"'
  exit 0
fi
aid=$(echo "$rel" | jq -r --arg n "$NAME" '.assets[] | select(.name==$n) | .id')
[ -n "$aid" ] || { echo "No file $NAME in $ID. Run without a file name to list."; exit 1; }
DEST="$HOME/storage/downloads"; [ -d "$DEST" ] || DEST="."
curl -fL --progress-bar -H "Authorization: Bearer $token" -H "Accept: application/octet-stream" -o "$DEST/$NAME" "https://api.github.com/repos/$REPO/releases/assets/$aid"
echo "saved $DEST/$NAME"
