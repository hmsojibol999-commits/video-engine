#!/usr/bin/env python3
"""Accuracy test for tasks 11-16 (task 18): builds files with known faults and clean controls, then scores.

Usage: python scripts/accuracy_extra.py <workdir>   (needs ffmpeg, numpy, ai-edge-litert, faster-whisper, edge-tts)
"""
import json
import subprocess
import sys
from pathlib import Path

import analyze_compare
import analyze_job
import analyze_media

DIR = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/acc")
ROWS = []   # (name, is_fault, passed, detail)


def ff(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)


def lav(source):
    return ["-f", "lavfi", "-i", source]


def run(path):
    report, _ = analyze_media.analyze(path, DIR / f"out_{path.stem}")
    return report


def fault(name, passed, detail=""):
    ROWS.append((name, True, bool(passed), str(detail)))


def clean(name, passed, detail=""):
    ROWS.append((name, False, bool(passed), str(detail)))


def near(spans, a, b, slack=0.6):
    return any(abs(s["start"] - a) <= slack and abs(s["end"] - b) <= slack for s in spans)


def audio():
    for hz in (110, 220, 330):
        path = DIR / f"sine{hz}.wav"
        ff(*lav(f"sine=f={hz}:d=5"), str(path))
        report = run(path)
        pitch = report["voice"]["pitch"]
        fault(f"pitch {hz} Hz", pitch and abs(pitch["median_hz"] - hz) <= hz * 0.03, pitch and pitch["median_hz"])
        clean(f"no pauses in steady {hz} Hz", not report["voice"]["pauses"], report["voice"]["pauses"])
    path = DIR / "noise.wav"
    ff(*lav("anoisesrc=d=6:a=0.2"), str(path))
    report = run(path)
    pitch = report["voice"]["pitch"]
    clean("no sure pitch in white noise", pitch is None or pitch["unsure"], pitch)
    fault("noise tag on white noise", any(e["tag"] == "noise" for e in report.get("sounds", [])), report.get("sounds", report.get("sounds_error")))
    path = DIR / "gap.wav"
    ff(*lav("sine=f=220:d=10"), "-af", "volume=0:enable='between(t,4,6.5)'", str(path))
    report = run(path)
    fault("pause 4-6.5 s", any(abs(p["start"] - 4) < 0.2 and abs(p["length"] - 2.5) < 0.2 for p in report["voice"]["pauses"]), report["voice"]["pauses"])
    silent = [s for s in report["timeline"] if s["audio"] == "silent"]
    fault("timeline silent span", near(silent, 4, 6.5, 1.0), silent)
    analyze_job.OUT = DIR / "out_zoom"
    analyze_job.measure(path, 2, 9)
    zoom = json.loads((analyze_job.OUT / "report.json").read_text())
    fault("zoom keeps whole-file times", near(zoom["silence"], 4, 6.5, 0.2), zoom["silence"])


def video():
    enc = ["-pix_fmt", "yuv420p", "-c:v", "libx264", "-c:a", "aac", "-shortest"]
    bad = DIR / "bad.mp4"
    ff(*lav("testsrc2=s=640x360:d=10"), *lav("smptebars=s=640x360:d=2"), *lav("sine=f=220:d=12"), "-filter_complex",
       "[0:v]boxblur=12:enable='between(t,3,5)',drawbox=c=black:t=fill:enable='between(t,7,8)'[x];[x][1:v]concat=n=2:v=1[v]",
       "-map", "[v]", "-map", "2:a", *enc, str(bad))
    report = run(bad)
    kind = lambda k: [f for f in report["findings"] if f["kind"] == k]
    fault("blur 3-5 s", near(kind("blurry"), 3, 5), kind("blurry"))
    fault("black 7-8 s", near(kind("black"), 7, 8), kind("black"))
    fault("sound over black", near(kind("sound_on_black"), 7, 8), kind("sound_on_black"))
    fault("still picture 10-12 s", near(kind("frozen"), 10, 12), kind("frozen"))
    fault("scene change at 10 s", any(abs(t - 10) < 0.2 for t in report["scenes"]), report["scenes"])
    fault("problem frame sheet made", (DIR / "out_bad" / "problems.jpg").exists())
    picture = ("black", "frozen", "blurry", "sound_on_black")
    good = DIR / "good.mp4"
    ff(*lav("testsrc2=s=640x360:d=8"), *lav("sine=f=220:d=8"), *enc, str(good))
    report = run(good)
    found = [f["text"] for f in report["findings"] if f["kind"] in picture]
    clean("clean video: no picture findings", not found, found)
    clean("clean video: no scene changes", not report["scenes"], report["scenes"])
    plain = DIR / "plain.mp4"
    ff(*lav("testsrc2=s=640x360:d=8"), *lav("gradients=s=640x360:d=3:speed=0.05"), *lav("sine=f=220:d=11"), "-filter_complex",
       "[0:v]format=yuv420p[a];[1:v]format=yuv420p,fps=25[b];[a][b]concat=n=2:v=1[v]", "-map", "[v]", "-map", "2:a", *enc, str(plain))
    report = run(plain)
    found = [f["text"] for f in report["findings"] if f["kind"] == "blurry"]
    clean("sharp but plain slide not called blurry", not found, found)


def compare():
    texts = {"a": "The river flows north through the old city. Many boats carry rice every morning.",
             "b": "The river flows south through the old city. Many boats carry rice every single morning."}
    for name, text in texts.items():
        subprocess.run(["edge-tts", "--voice", "en-US-JennyNeural", "--text", text, "--write-media", str(DIR / f"{name}.mp3")], check=True)
        box = ["-vf", "drawbox=x=0:y=0:w=200:h=120:color=red:t=fill:enable='between(t,3,5)'"] if name == "b" else []
        ff(*lav("testsrc=s=320x180:d=7"), "-i", str(DIR / f"{name}.mp3"), *box, "-c:v", "libx264", "-c:a", "aac", "-shortest", str(DIR / f"{name}.mp4"))
    ff("-i", str(DIR / "a.mp4"), "-c:v", "libx264", "-crf", "35", "-c:a", "aac", "-b:a", "64k", str(DIR / "a_low.mp4"))
    analyze_compare.compare(DIR / "a.mp4", DIR / "b.mp4", DIR / "cmp")
    got = json.loads((DIR / "cmp" / "compare.json").read_text())
    words = [(analyze_compare.norm(d["before"]), analyze_compare.norm(d["after"])) for d in got["words"]]
    fault("compare: changed word", ("north", "south") in words, words)
    fault("compare: added word", ("", "single") in words, words)
    clean("compare: no other word differences", len(words) <= 2, words)
    fault("compare: picture 3-5 s", got["picture"] == [[3, 5]], got["picture"])
    analyze_compare.compare(DIR / "a.mp4", DIR / "a_low.mp4", DIR / "cmp2")
    got = json.loads((DIR / "cmp2" / "compare.json").read_text())
    clean("compare: re-encoded copy has no differences", not got["words"] and not got["picture"], got)


if __name__ == "__main__":
    DIR.mkdir(parents=True, exist_ok=True)
    for part in (audio, video, compare):
        try:
            part()
        except Exception as error:
            fault(f"{part.__name__} part crashed", False, f"{type(error).__name__}: {error}")
    faults = [r for r in ROWS if r[1]]
    cleans = [r for r in ROWS if not r[1]]
    print(f"RESULT caught {sum(r[2] for r in faults)}/{len(faults)}, false alarms {sum(not r[2] for r in cleans)}/{len(cleans)}")
    for name, is_fault, passed, detail in ROWS:
        label = "ok" if passed else "MISSED" if is_fault else "FALSE ALARM"
        print(f"RESULT {label}: {name}" + ("" if passed else f" | {detail[:200]}"))
