#!/usr/bin/env bash
# Test of gl_join.py (project video-editor-engine, task 13). Runs INSIDE the render image, repo at /w:
#   docker run --rm -v "$PWD":/w -v /tmp/work:/work -v "$CLAUDE_OUT":/out IMAGE bash /w/scripts/test_gl_join.sh
set -e
cd /w
W=/work/glj; mkdir -p $W
ffmpeg -hide_banner -loglevel error -y -f lavfi -i testsrc2=s=540x960:r=30:d=3 -f lavfi -i sine=f=330:d=3 -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest $W/a.mp4
ffmpeg -hide_banner -loglevel error -y -f lavfi -i rgbtestsrc=s=540x960:r=30:d=3 -f lavfi -i sine=f=660:d=3 -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest $W/b.mp4
cd scripts
python gl_join.py $W/a.mp4 $W/b.mp4 $W/out.mp4 --name crosswarp --dur 0.8 --ease inOut
cd ..
ffprobe -v error -show_entries stream=codec_type,width,height,nb_frames -of csv=p=0 $W/out.mp4
T="select='eq(n,50)+eq(n,58)+eq(n,66)+eq(n,74)'"  # transition spans frames 66-89 of the result (A without tail is 2.2 s = 66 frames)
ffmpeg -hide_banner -loglevel error -y -i $W/out.mp4 -vf "select='eq(n,60)+eq(n,70)+eq(n,78)+eq(n,86)+eq(n,95)',scale=216:384,tile=5x1" -frames:v 1 /out/gl_join_sheet.jpg
echo "--- unknown name must fail with a clear message:"
cd scripts
python gl_join.py $W/a.mp4 $W/b.mp4 $W/bad.mp4 --name nope 2>&1 | tail -n 2 || true
