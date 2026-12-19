#!/usr/bin/env bash
# Test of photo_parallax.py (project video-editor-engine, task 14). Runs INSIDE the render image, repo at /w:
#   docker run --rm -v "$PWD":/w -v /tmp/work:/work -v "$CLAUDE_OUT":/out IMAGE bash /w/scripts/test_parallax.sh
set -e
cd /w
W=/work/par; mkdir -p $W
pip install -q "rembg[cpu]" 2>&1 | tail -n 1 || true
curl -fsSL -o $W/photo.jpg https://raw.githubusercontent.com/opencv/opencv/4.x/samples/data/messi5.jpg
ffprobe -v error -show_entries stream=width,height -of csv=p=0 $W/photo.jpg
T0=$(date +%s)
python scripts/photo_parallax.py $W/photo.jpg $W/par.mp4 --dur 4 --size 540x960 --focus 0.5,0.4
echo "seconds: $(( $(date +%s) - T0 ))"
ffprobe -v error -show_entries stream=width,height,nb_frames -of csv=p=0 $W/par.mp4
ffmpeg -hide_banner -loglevel error -y -i $W/par.mp4 -vf "select='eq(n,0)+eq(n,60)+eq(n,119)',scale=270:480,tile=3x1" -frames:v 1 /out/parallax_sheet.jpg
# plan check: use the clip inside edit_run.py
cat > $W/plan.json <<'JSON'
{"v":1,"size":[540,960],"fps":30,"media":{"a":"par.mp4"},"clips":[{"src":"a","in":0,"out":4}],"texts":[{"at":1,"dur":2,"text":"Parallax","pos":"top"}]}
JSON
python scripts/edit_run.py $W/plan.json $W $W/out.mp4
