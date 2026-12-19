"""Task 8: make the fixtures, then run the measurements and both transcripts on every one.

Usage: python scripts/accuracy_run.py <workdir>   (then: node scripts/accuracy_score.mjs <workdir>)
The transcript here is the faster-whisper fallback: Cloudflare Whisper is only reachable from the Worker.
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import analyze_media
import transcribe_check
import transcribe_fallback

work = Path(sys.argv[1])
fx = work / "fx"
subprocess.run([sys.executable, str(HERE / "make_fixtures.py"), str(fx)], check=True)
for name in json.loads((fx / "answers.json").read_text())["files"]:
    out = work / name
    analyze_media.analyze(fx / name, out)
    (out / "transcript.json").write_text(json.dumps(transcribe_fallback.transcribe(fx / name)))
    (out / "second.json").write_text(json.dumps(transcribe_check.transcribe(fx / name)))
    print("analyzed", name, flush=True)
