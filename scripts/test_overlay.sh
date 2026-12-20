#!/usr/bin/env bash
# Test of the alpha overlay path (project video-editor-engine, task 11). Runs INSIDE the render image, repo at /w:
#   docker run --rm -v "$PWD":/w -v /tmp/work:/work -v "$CLAUDE_OUT":/out IMAGE bash /w/scripts/test_overlay.sh
set -e
cd /w
W=/work/ov; mkdir -p $W
cat > $W/ov.html <<'HTML'
<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;background:transparent}
#bar{position:absolute;left:40px;right:40px;bottom:140px;height:120px;border-radius:24px;background:#ff3366;color:#fff;font:700 52px sans-serif;display:flex;align-items:center;padding-left:32px;box-sizing:border-box}
#dot{position:absolute;width:80px;height:80px;border-radius:50%;background:#ffd400;top:300px}
</style></head><body><div id="bar">HELLO OVERLAY</div><div id="dot"></div>
<script>
window.DURATION=3;
function seek(t){var p=Math.min(Math.max(t/0.6,0),1);var e=1-Math.pow(1-p,3);
var b=document.getElementById('bar');b.style.transform='translateX('+((1-e)*-700)+'px)';b.style.opacity=Math.min(1,t/0.3);
document.getElementById('dot').style.left=(40+t*150)+'px';}
seek(0);
</script></body></html>
HTML
python scripts/overlay_render.py $W/ov.html $W/ov.webm --size 540x960 --fps 30
ffmpeg -hide_banner -loglevel error -y -f lavfi -i testsrc2=s=540x960:r=30:d=4 -c:v libx264 -pix_fmt yuv420p $W/base.mp4
echo "--- alpha plane of overlay frame at 1.5 s (YMIN 0 = transparent pixels, YMAX 255 = solid pixels)"
ffmpeg -hide_banner -loglevel error -ss 1.5 -c:v libvpx-vp9 -i $W/ov.webm -frames:v 1 -vf "alphaextract,signalstats,metadata=mode=print:file=-" -f null - | grep -E 'YMIN|YMAX|YAVG'
cat > $W/plan.json <<'JSON'
{"v":1,"size":[540,960],"fps":30,"media":{"a":"base.mp4","o":"ov.webm"},
 "clips":[{"src":"a","in":0,"out":4}],
 "overlays":[{"src":"o","at":0.5}]}
JSON
python scripts/edit_run.py $W/plan.json $W $W/out.mp4
python scripts/media_probe.py $W/po $W/out.mp4 | tail -n 4
cp $W/po/out_frames.jpg /out/
