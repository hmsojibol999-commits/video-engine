#!/usr/bin/env bash
# Test of the words mapping (project video-editor-engine, task 22): transcript SOURCE seconds -> OUTPUT seconds through cuts.
# Runs INSIDE the render image, repo at /w:
#   docker run --rm -v "$PWD":/w -v /tmp/work:/work -v "$CLAUDE_OUT":/out IMAGE bash /w/scripts/test_words.sh
# Expected values are worked out by hand from the plans below (no render needed except a 10 s test clip).
set -e
cd /w
W=/work/words; rm -rf $W; mkdir -p $W
ffmpeg -hide_banner -loglevel error -y -f lavfi -i testsrc2=s=540x960:r=30:d=10 -f lavfi -i sine=f=330:d=10 -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest $W/src.mp4
# words (SOURCE seconds): before clip 1, inside 1, spans the end of 1, in the cut gap, inside 2, inside 3 (speed 2)
cat > $W/tr.json <<'JSON'
{"segments":[{"words":[{"w":"early","s":0.5,"e":0.8},{"w":"one","s":1.2,"e":1.5},{"w":"span","s":2.9,"e":3.3},{"w":"gone","s":3.6,"e":3.9},{"w":"two","s":5.5,"e":5.8},{"w":"fast","s":9.0,"e":9.4}]}]}
JSON
# clips: 1-3 (2 s), 5-8 (3 s), 8-10 at speed 2 (1 s) -> starts 0, 2, 5 without transitions
cat > $W/p1.json <<'JSON'
{"v":1,"size":[540,960],"fps":30,"media":{"a":"src.mp4"},"clips":[{"src":"a","in":1,"out":3},{"src":"a","in":5,"out":8},{"src":"a","in":8,"out":10,"speed":2}]}
JSON
# same with a 0.4 s fade between clips -> starts 0, 1.6, 4.2
cat > $W/p2.json <<'JSON'
{"v":1,"size":[540,960],"fps":30,"media":{"a":"src.mp4"},"trans":{"type":"fade","dur":0.4},"clips":[{"src":"a","in":1,"out":3},{"src":"a","in":5,"out":8},{"src":"a","in":8,"out":10,"speed":2}]}
JSON
python scripts/edit_run.py $W/p1.json $W $W/x.mp4 --words $W/tr.json --words-src a --words-out $W/w1.json --words-only
python scripts/edit_run.py $W/p2.json $W $W/x.mp4 --words $W/tr.json --words-src a --words-out $W/w2.json --words-only
test ! -e $W/x.mp4 && echo "words-only wrote no video (as intended)"
python - <<PY
import json
def load(n): return json.load(open("$W/"+n))
def check(name, got, want):
    ok = len(got) == len(want) and all(g["text"] == w[0] and abs(g["start"] - w[1]) < 0.002 and abs(g["end"] - w[2]) < 0.002 for g, w in zip(got, want))
    print(name, "OK" if ok else "WRONG", [(g["text"], g["start"], g["end"]) for g in got])
    if not ok: raise SystemExit(1)
# no transitions: one 0.2-0.5, span dropped (middle 3.1 is after out 3), gone dropped, two 2.5-2.8, fast 5+(9.0-8)/2=5.5 .. 5.7
check("plain ", load("w1.json"), [("one", 0.2, 0.5), ("two", 2.5, 2.8), ("fast", 5.5, 5.7)])
# fade 0.4: starts 0, 1.6, 4.2 -> two 2.1-2.4, fast 4.7-4.9
check("fade   ", load("w2.json"), [("one", 0.2, 0.5), ("two", 2.1, 2.4), ("fast", 4.7, 4.9)])
PY
# edit_job pre steps: words + overlay with __WORDS__ (run_pre called directly; needs media/ and out/ in the repo folder)
mkdir -p media out/up; cp $W/src.mp4 $W/tr.json media/
export JOB_ID=0123456789abcdef0123456789abcdef MEDIA_ID=media-test-0001
python - <<'PY'
import json, sys
sys.path.insert(0, "scripts")
import edit_job
plan = json.load(open("/work/words/p1.json"))
html = '<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;background:transparent}#c{position:absolute;left:0;right:0;top:640px;text-align:center;font:800 52px sans-serif;color:#fff}</style><script src="lib/toolbox.js"></script></head><body><div id="c"></div><script>window.DURATION=6;const W=__WORDS__;function seek(t){FX.kinetic(document.getElementById("c"),t,W,{per:3});}seek(0);</script></body></html>'
steps = [{"type": "words", "out": "w1.json", "plan": plan, "transcript": "tr.json", "src": "a"},
         {"type": "overlay", "out": "k.webm", "size": "540x960", "html": html, "words": "w1.json"}]
for line in edit_job.run_pre(steps, False, {}):
    print(line)
PY
ls -l media | tail -n 4
ffmpeg -hide_banner -loglevel error -y -c:v libvpx-vp9 -ss 2.6 -i media/k.webm -frames:v 1 -vf "alphaextract,signalstats,metadata=mode=print:file=-" -f null - | grep YAVG | head -1 | sed 's/^/alpha at 2.6 s (word two is on): /'
rm -rf media out
