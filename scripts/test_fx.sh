#!/usr/bin/env bash
# Test of plan 'fx' (project video-editor-engine, task 12). Runs INSIDE the render image, repo at /w:
#   docker run --rm -v "$PWD":/w -v /tmp/work:/work -v "$CLAUDE_OUT":/out IMAGE bash /w/scripts/test_fx.sh
# Frames outside the windows are NOT bit-identical (two encodes differ, about 40 dB); the effect shows as a clearly lower PSNR inside the windows.
set -e
cd /w
W=/work/fx; mkdir -p $W
ffmpeg -hide_banner -loglevel error -y -f lavfi -i testsrc2=s=540x960:r=30:d=4 -c:v libx264 -pix_fmt yuv420p $W/base.mp4
cat > $W/plain.json <<'JSON'
{"v":1,"size":[540,960],"fps":30,"media":{"a":"base.mp4"},"clips":[{"src":"a","in":0,"out":4}]}
JSON
cat > $W/fx.json <<'JSON'
{"v":1,"size":[540,960],"fps":30,"media":{"a":"base.mp4"},"clips":[{"src":"a","in":0,"out":4}],
 "fx":[{"type":"punch","at":1.0,"dur":0.5,"power":0.12},{"type":"shake","at":2.0,"dur":0.5,"power":18},{"type":"glitch","at":3.0,"dur":0.5,"power":12}]}
JSON
python scripts/edit_run.py $W/plain.json $W $W/plain.mp4
python scripts/edit_run.py $W/fx.json $W $W/fx.mp4
ffprobe -v error -show_entries stream=width,height,nb_frames -of csv=p=0 $W/fx.mp4
ffmpeg -hide_banner -loglevel error -y -i $W/plain.mp4 -i $W/fx.mp4 -lavfi "psnr=stats_file=$W/psnr.txt" -f null -
mean() { awk -v a=$1 -v b=$2 '{split($1,x,":"); n=x[2]; split($0,y,"psnr_avg:"); split(y[2],z," "); if (n>=a && n<=b) {s+=z[1]; c++}} END{printf "%.1f", s/c}' $W/psnr.txt; }
out=$(mean 5 29)
for w in 1:31:45 2:61:75 3:91:105; do
  IFS=: read k a b <<< "$w"
  echo "fx $k: mean PSNR inside window $a-$b = $(mean $a $b) dB (quiet frames 5-29 = $out dB; re-encode alone gives about 40 dB)"
done
ffmpeg -hide_banner -loglevel error -y -i $W/fx.mp4 -vf "select='eq(n,37)+eq(n,67)+eq(n,97)',scale=270:480,tile=3x1" -frames:v 1 /out/fx_sheet.jpg
