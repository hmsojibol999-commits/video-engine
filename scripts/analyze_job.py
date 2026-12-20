"""Runner side of the analyze_media tool (task 7a). Runs inside the render image.

Reads ANALYZE_PAYLOAD (JSON): {source: {job_id | url | fixture}, mode: measure | fallback | second | compare | ear, before?, start?, end?}
Writes to out/:
  measure : report.json, report.txt, spectrogram.jpg, wave.jpg, frames.jpg, chunks.json + chunk_NNN.mp3 (16 kHz mono, for Cloudflare Whisper)
  fallback: transcript.json (faster-whisper)
  second  : second.json (wav2vec2, a different model family)
  ear     : ear.txt (scripts/ear_report.py; payload lines [{start,length,text}], models true = emotion + naturalness)
Nothing here guesses: a failed step writes its error to out/error.txt and exits 1.
"""
import json
import os
import subprocess
import sys
import urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

OUT = Path("out")
MAX_BYTES = 400 * 1024 * 1024


def fail(message):
    OUT.mkdir(exist_ok=True)
    (OUT / "error.txt").write_text(message[:1500])
    print("ERROR:", message)
    sys.exit(1)


def fetch(source, target):
    if source.get("fixture"):
        subprocess.run([sys.executable, str(HERE / "make_fixtures.py"), "/tmp/fx"], check=True, capture_output=True)
        name = Path(source["fixture"]).name
        path = Path("/tmp/fx") / name
        if not path.exists():
            fail(f"fixture {name} not found")
        target.write_bytes(path.read_bytes())
        return
    if source.get("job_id"):
        jid = source["job_id"]
        if not (len(jid) == 32 and all(c in "0123456789abcdef" for c in jid)):
            fail("bad job_id")
        repo, token = os.environ["GITHUB_REPOSITORY"], os.environ["GH_TOKEN"]
        meta = subprocess.run(["curl", "-fsS", "-H", f"Authorization: Bearer {token}", f"https://api.github.com/repos/{repo}/releases/tags/docuvideo-{jid}"],
                              capture_output=True, text=True)
        if meta.returncode:
            fail(f"no release docuvideo-{jid} (finished render? already deleted?)")
        assets = {a["name"]: a["url"] for a in json.loads(meta.stdout)["assets"]}
        name = next((n for n in ("video.mp4", "voice.mp3", "audio.mp3") if n in assets), None) or next((n for n in assets if n.endswith((".mp4", ".mp3", ".wav"))), None)
        if not name:
            fail("release has no video or audio file (a preview release holds only images)")
        got = subprocess.run(["curl", "-fsSL", "--max-filesize", str(MAX_BYTES), "-H", f"Authorization: Bearer {token}", "-H", "Accept: application/octet-stream", "-o", str(target), assets[name]])
        if got.returncode:
            fail("download of the render file failed")
        return
    url = source.get("url", "")
    parts = urllib.parse.urlparse(url)
    if parts.scheme != "https" or not parts.hostname:
        fail("url must be https")
    got = subprocess.run(["curl", "-fsSL", "--proto", "=https", "--proto-redir", "=https", "--max-filesize", str(MAX_BYTES), "--max-time", "240", "-o", str(target), url])
    if got.returncode:
        fail(f"download failed (curl exit {got.returncode})")


def plan_chunks(duration, silences, target=60.0, longest=90.0):
    """Same rule as planChunks in src/transcript.ts: cut in the silence nearest the target."""
    plan, begin = [], 0.0
    while duration - begin > longest:
        goal, limit = begin + target, begin + longest
        cut, best = goal, float("inf")
        for s in silences:
            mid = (s["start"] + s["end"]) / 2
            if mid <= begin + 5 or mid >= limit:
                continue
            if abs(mid - goal) < best:
                best, cut = abs(mid - goal), mid
        plan.append((begin, cut))
        begin = cut
    plan.append((begin, duration))
    return plan


def measure(media, start=None, end=None):
    import analyze_media
    offset, zoom = 0.0, start is not None or end is not None
    if zoom:                                   # task 14: cut the part, measure only that
        whole = analyze_media.ffprobe(media)
        offset = max(0.0, float(start or 0))
        stop = min(float(end), whole["duration"]) if end is not None else whole["duration"]
        if stop - offset < 1:
            fail(f"zoom part must be at least 1 s inside the file ({whole['duration']:.1f} s long)")
        part = Path("/tmp/part.mkv")
        cmd = ["ffmpeg", "-y", "-v", "error", "-ss", f"{offset:.3f}", "-t", f"{stop - offset:.3f}", "-i", str(media)]
        cmd += ["-c:v", "libx264", "-preset", "ultrafast", "-crf", "20"] if whole["video"] else ["-vn"]
        subprocess.run(cmd + ["-c:a", "aac", str(part)], check=True)
        media = part
    report, text = analyze_media.analyze(media, OUT, 12, offset, zoom)
    print(text)
    info = report["probe"]
    if info["audio"]:
        chunks = []
        relative = [dict(s, start=s["start"] - offset, end=s["end"] - offset) for s in report["silence"]]
        for i, (a, b) in enumerate(plan_chunks(info["duration"], relative)):
            name = f"chunk_{i:03d}.mp3"
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", str(media), "-vn", "-ac", "1", "-ar", "16000", "-b:a", "32k", str(OUT / name)], check=True)
            chunks.append({"file": name, "start": round(a + offset, 3), "end": round(b + offset, 3), "bytes": (OUT / name).stat().st_size})
        (OUT / "chunks.json").write_text(json.dumps(chunks))


def main():
    payload = json.loads(os.environ["ANALYZE_PAYLOAD"])
    mode = payload.get("mode", "measure")
    OUT.mkdir(exist_ok=True)
    media = Path("/tmp/media.bin")
    fetch(payload.get("source", {}), media)
    if mode == "compare":
        import analyze_compare
        old = Path("/tmp/before.bin")
        fetch(payload.get("before", {}), old)
        print(analyze_compare.compare(old, media, OUT))
        return
    start, end = payload.get("start"), payload.get("end")
    if mode == "measure":
        measure(media, start, end)
    elif mode == "fallback":
        import transcribe_fallback
        (OUT / "transcript.json").write_text(json.dumps(transcribe_fallback.transcribe(media, "small.en", start, end)))
    elif mode == "second":
        import transcribe_check
        (OUT / "second.json").write_text(json.dumps(transcribe_check.transcribe(media, start, end)))
    elif mode == "ear":
        import ear_report
        lines = payload.get("lines") or []
        if not lines:
            fail("ear check needs speech lines")
        (OUT / "ear.txt").write_text(ear_report.run(media, lines[:60], bool(payload.get("models"))))
    else:
        fail(f"unknown mode {mode}")


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as error:  # a crash is reported, not hidden
        fail(f"{type(error).__name__}: {error}")
