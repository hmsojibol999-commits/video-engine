#!/usr/bin/env bash
# Task 15 of video-editor-engine: ~30 s test edit with motion graphics, built from TEST media only. Runs INSIDE the render image, repo at /w:
#   docker run --rm -v "$PWD":/w -v /tmp/work:/work -v "$CLAUDE_OUT":/out IMAGE bash /w/scripts/test_motion30.sh
# Chain: parallax photo clip (A) -> gl_join crosswarp -> edited clip with punch/shake/glitch (B) -> gl_join -> graded clip (C)
#        -> final edit_run: music (ducked) + FX.kinetic overlay. Then measurements. Nothing here is a quality claim: it measures.
set -e
cd /w
W=/work/m30; mkdir -p $W
t0=$(date +%s); lap() { echo "[lap] $1: $(( $(date +%s) - t0 )) s since start"; }
pip install -q "rembg[cpu]" 2>&1 | tail -n 1 || true
curl -fsSL -o $W/photo.jpg https://raw.githubusercontent.com/opencv/opencv/4.x/samples/data/messi5.jpg
lap setup
# --- A: parallax photo clip (6 s) + silent audio so gl_join can crossfade sound
python scripts/photo_parallax.py $W/photo.jpg $W/par.mp4 --dur 6 --size 540x960 --focus 0.5,0.4
ffmpeg -hide_banner -loglevel error -y -i $W/par.mp4 -f lavfi -i anullsrc=r=44100:cl=stereo -shortest -c:v copy -c:a aac $W/par_a.mp4
lap parallax
# --- test sources for B and C (picture + tone)
ffmpeg -hide_banner -loglevel error -y -f lavfi -i testsrc2=s=540x960:r=30:d=15 -f lavfi -i sine=f=330:d=15 -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest $W/srcb.mp4
ffmpeg -hide_banner -loglevel error -y -f lavfi -i rgbtestsrc=s=540x960:r=30:d=15 -f lavfi -i sine=f=660:d=15 -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest $W/srcc.mp4
ffmpeg -hide_banner -loglevel error -y -f lavfi -i sine=f=220:d=36 -f lavfi -i sine=f=330:d=36 -filter_complex amix=inputs=2:normalize=0,volume=0.5 $W/music.wav
cat > $W/pa.json <<'JSON'
{"v":1,"size":[540,960],"fps":30,"media":{"a":"par_a.mp4"},"clips":[{"src":"a","in":0,"out":6}],"texts":[{"at":0.5,"dur":3,"text":"Parallax photo","pos":"top"}]}
JSON
cat > $W/pb.json <<'JSON'
{"v":1,"size":[540,960],"fps":30,"media":{"a":"srcb.mp4"},"clips":[{"src":"a","in":0,"out":12,"zoom":[1.0,1.12]}],
 "fx":[{"type":"punch","at":1.5,"dur":0.5,"power":0.12},{"type":"shake","at":4.0,"dur":0.5,"power":18},{"type":"glitch","at":7.0,"dur":0.5,"power":12}],
 "texts":[{"at":1,"dur":3,"text":"Punch, shake, glitch","pos":"top"}]}
JSON
cat > $W/pc.json <<'JSON'
{"v":1,"size":[540,960],"fps":30,"media":{"a":"srcc.mp4"},"clips":[{"src":"a","in":0,"out":14}],
 "grade":{"saturation":1.3,"contrast":1.05},"texts":[{"at":1,"dur":3,"text":"Color grade","pos":"top"}]}
JSON
for k in a b c; do python scripts/edit_run.py $W/p$k.json $W $W/e$k.mp4; done
lap edits
# --- joins with GL transitions (pairwise)
(cd scripts && python gl_join.py $W/ea.mp4 $W/eb.mp4 $W/ab.mp4 --name crosswarp --dur 0.8 --ease inOut)
lap join1
(cd scripts && python gl_join.py $W/ab.mp4 $W/ec.mp4 $W/abc.mp4 --name crosswarp --dur 0.8 --ease inOut)
lap join2
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 $W/abc.mp4)
echo "joined length: $D s (planned 6+12+14-1.6 = 30.4)"
# --- kinetic overlay (word times are OUTPUT seconds of the final edit; the final edit is one clip, so they equal joined time)
cat > $W/k.html <<'HTML'
<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;background:transparent}
#c{position:absolute;left:0;right:0;top:640px;text-align:center;font:800 52px sans-serif;color:#fff;text-shadow:0 4px 12px #000;padding:0 24px}
</style><script src="lib/toolbox.js"></script></head><body><div id="c"></div>
<script>
window.DURATION=30;
const S1='Claude writes the plan and the engine runs it'.split(' ');
const S2='Preview first then the final render'.split(' ');
const W=[];
S1.forEach((w,i)=>W.push({text:w,start:2+i*0.55,end:2.5+i*0.55}));
S2.forEach((w,i)=>W.push({text:w,start:16+i*0.55,end:16.5+i*0.55}));
function seek(t){FX.kinetic(document.getElementById('c'),t,W,{per:3});}
seek(0);
</script></body></html>
HTML
python scripts/overlay_render.py $W/k.html $W/k.webm --size 540x960 --fps 30
lap overlay
# --- final edit: music (ducked) + overlay
python - <<PY
import json
d=float("$D")-0.05
json.dump({"v":1,"size":[540,960],"fps":30,"media":{"a":"abc.mp4","m":"music.wav","o":"k.webm"},
 "clips":[{"src":"a","in":0,"out":round(d,2)}],"music":{"src":"m","vol":0.2,"duck":True},"overlays":[{"src":"o","at":0}]},open("$W/pf.json","w"))
PY
python scripts/edit_run.py $W/pf.json $W $W/final.mp4
lap final
# --- measurements (no judgement by eye beyond the frame sheet)
ffprobe -v error -show_entries stream=codec_type,width,height,nb_frames,r_frame_rate -show_entries format=duration,size -of compact $W/final.mp4
ffmpeg -hide_banner -nostats -i $W/final.mp4 -af ebur128=peak=true -f null - 2>&1 | grep -E 'I:|LRA:|Peak:' | tail -n 3
ffmpeg -hide_banner -nostats -i $W/final.mp4 -vf "freezedetect=n=0.001:d=1,blackdetect=d=0.2:pic_th=0.98" -an -f null - 2>&1 | grep -E 'freeze_start|freeze_end|black_start|black_end' | head -n 12 || true
echo "--- analyze_media.py:"
(cd scripts && python analyze_media.py $W/final.mp4 $W/rep --frames 8 2>&1 | tail -n 5; head -n 40 $W/rep/report.txt) || echo "analyze_media.py failed in the image (see above)"
# frame sheet: 2.0 parallax+kinetic, 5.6 join1, 6.9 punch, 9.3 shake, 12.3 glitch, 16.8 join2, 17.5 grade, 24 grade+kinetic
SEL="select='eq(n,60)+eq(n,168)+eq(n,207)+eq(n,279)+eq(n,369)+eq(n,504)+eq(n,525)+eq(n,720)',scale=270:480,tile=4x2"
ffmpeg -hide_banner -loglevel error -y -i $W/final.mp4 -vf "$SEL" -frames:v 1 -q:v 4 /out/motion30_sheet.jpg
ls -l /out
lap done
