#!/usr/bin/env bash
# Test of the editing pipeline (project video-editor-engine). Runs INSIDE the render image with the repo mounted at /w:
#   docker run --rm -v "$PWD":/w -v /tmp/work:/work -v "$CLAUDE_OUT":/out IMAGE bash /w/scripts/test_edit_pipeline.sh
# Makes its own fixtures (no user media), transcribes, builds subtitles, renders with and without music ducking,
# prints loudness windows and a probe of the result, and copies the frame sheet to /out.
set -e
cd /w
W=/work; mkdir -p $W/fx $W/po $W/ed $W/tr
pip install -q faster-whisper 2>&1 | tail -n 0
edge-tts --voice en-US-AriaNeural --text "Today I am going to Dhaka. The weather is very nice. We will all take photos together." --write-media $W/fx/en.mp3
ffmpeg -hide_banner -loglevel error -y -f lavfi -i testsrc2=s=540x960:r=30:d=7 -i $W/fx/en.mp3 -map 0:v -map 1:a -c:v libx264 -preset ultrafast -pix_fmt yuv420p -c:a aac -shortest $W/fx/speech.mp4
ffmpeg -hide_banner -loglevel error -y -f lavfi -i testsrc2=s=1600x1200 -frames:v 1 $W/fx/photo.jpg
ffmpeg -hide_banner -loglevel error -y -f lavfi -i "sine=f=220:d=20" -f lavfi -i "sine=f=330:d=20" -filter_complex "amix=inputs=2:normalize=0,volume=5" $W/fx/music.mp3
python scripts/media_transcribe.py $W/fx/speech.mp4 $W/tr/s --lang en --model small 2>&1 | grep -v -E 'Warning|onnxruntime' | head -n 4
python scripts/subs_from_transcript.py $W/tr/s/transcript.json a > $W/tr/lines.json
echo "--- subtitle lines:"; cat $W/tr/lines.json
W=$W python - <<'PY'
import json, os
W = os.environ["W"]
lines = json.load(open(W + "/tr/lines.json"))
plan = {"v": 1, "size": [540, 960], "fps": 30,
        "media": {"a": "speech.mp4", "p": "photo.jpg", "m": "music.mp3"},
        "clips": [{"src": "a", "in": 1.0, "out": 6.5}, {"src": "p", "dur": 2.0, "motion": "kenburns", "trans": {"type": "fade", "dur": 0.4}}],
        "subs": {"lines": lines, "pos": "bottom"},
        "texts": [{"at": 0.2, "dur": 3.5, "pos": "top", "text": "\u0986\u09ae\u09bf \u0986\u099c \u09a2\u09be\u0995\u09be\u09df \u09af\u09be\u099a\u09cd\u099b\u09bf\u0964 \u0986\u09ac\u09b9\u09be\u0993\u09af\u09bc\u09be \u0986\u099c \u0996\u09c1\u09ac \u09b8\u09c1\u09a8\u09cd\u09a6\u09b0\u0964 \u0986\u09ae\u09b0\u09be \u09b8\u09ac\u09be\u0987 \u09ae\u09bf\u09b2\u09c7 \u099b\u09ac\u09bf \u09a4\u09c1\u09b2\u09ac\u0964"}],
        "music": {"src": "m", "vol": 0.5, "duck": True}}
json.dump(plan, open(W + "/ed/plan_duck.json", "w"), ensure_ascii=False)
plan["music"]["duck"] = False
json.dump(plan, open(W + "/ed/plan_noduck.json", "w"), ensure_ascii=False)
PY
python scripts/edit_run.py $W/ed/plan_duck.json $W/fx $W/ed/duck.mp4
python scripts/edit_run.py $W/ed/plan_noduck.json $W/fx $W/ed/noduck.mp4
lufs() { ffmpeg -hide_banner -nostats -ss $2 -t $3 -i $1 -vn -af ebur128=framelog=quiet -f null - 2>&1 | grep -E '^\s+I:' | awk '{print $2}'; }
echo "--- loudness LUFS (speech window 1-3s | tail window 6-7.2s)"
echo "duck:   $(lufs $W/ed/duck.mp4 1 2) | $(lufs $W/ed/duck.mp4 6 1.2)"
echo "noduck: $(lufs $W/ed/noduck.mp4 1 2) | $(lufs $W/ed/noduck.mp4 6 1.2)"
python scripts/media_probe.py $W/po $W/ed/duck.mp4 | tail -n 6
cp $W/po/duck_frames.jpg /out/
