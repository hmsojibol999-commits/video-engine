#!/usr/bin/env bash
# Test of FX.kinetic as an alpha overlay (project video-editor-engine, task 12). Runs INSIDE the render image, repo at /w:
#   docker run --rm -v "$PWD":/w -v /tmp/work:/work -v "$CLAUDE_OUT":/out IMAGE bash /w/scripts/test_kinetic.sh
set -e
cd /w
W=/work/kin; mkdir -p $W
cat > $W/k.html <<'HTML'
<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;background:transparent}
#c{position:absolute;left:0;right:0;top:640px;text-align:center;font:800 64px sans-serif;color:#fff;text-shadow:0 4px 12px #000}
</style><script src="lib/toolbox.js"></script></head><body><div id="c"></div>
<script>
window.DURATION=3;
const W=[{text:'This',start:0.5,end:0.8},{text:'is',start:0.8,end:1.0},{text:'kinetic',start:1.0,end:1.5},{text:'caption',start:1.8,end:2.3},{text:'test',start:2.3,end:2.6}];
function seek(t){FX.kinetic(document.getElementById('c'),t,W,{per:3});}
seek(0);
</script></body></html>
HTML
python scripts/overlay_render.py $W/k.html $W/k.webm --size 540x960 --fps 30
for t in 0.2 0.9 1.4 2.0 2.9; do
  y=$(ffmpeg -hide_banner -loglevel error -ss $t -c:v libvpx-vp9 -i $W/k.webm -frames:v 1 -vf "alphaextract,signalstats,metadata=mode=print:file=-" -f null - | grep -E 'YAVG' | head -1)
  echo "alpha at $t s: $y"
done
ffmpeg -hide_banner -loglevel error -y -f lavfi -i testsrc2=s=540x960:r=30:d=3 -c:v libx264 -pix_fmt yuv420p $W/base.mp4
cat > $W/plan.json <<'JSON'
{"v":1,"size":[540,960],"fps":30,"media":{"a":"base.mp4","o":"k.webm"},"clips":[{"src":"a","in":0,"out":3}],"overlays":[{"src":"o","at":0}]}
JSON
python scripts/edit_run.py $W/plan.json $W $W/out.mp4
ffmpeg -hide_banner -loglevel error -y -i $W/out.mp4 -vf "select='eq(n,12)+eq(n,27)+eq(n,42)+eq(n,60)',crop=540:300:0:560,scale=270:150,tile=4x1" -frames:v 1 /out/kinetic_sheet.jpg
