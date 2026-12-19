"""Test for release_notes (standard library only): python scripts/test_release_notes.py"""
import pathlib
import sys
from types import SimpleNamespace

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import release_notes as rn

GOOD = {"streams": [{"codec_type": "video"}, {"codec_type": "audio"}], "format": {"duration": "54.02"}}

# flags: only exactly 1 turns a line on
assert rn.extra_lines("v.mp4", 54.0, "x", "<html>", env={}) == ""
assert rn.extra_lines("v.mp4", 54.0, "x", "<html>", env={"REPORT_V2": "0", "MEDIA_CHECK": "true"}) == ""

# engine + html ref
assert rn.html_ref("repo:examples/ep01.json", "") == "examples/ep01.json"
ref = rn.html_ref("abcd==", "<b>hi</b>")
assert ref.startswith("inline sha256:") and "(9 chars)" in ref, ref
assert rn.html_ref("abcd==", "<b>hi</b>") == ref
assert rn.html_ref("abcd==", "<b>ho</b>") != ref
out = rn.extra_lines("v.mp4", None, "repo:examples/a.json", "",
                     env={"REPORT_V2": "1", "GITHUB_SHA": "73017ce0000000", "GITHUB_REF_NAME": "dev"})
assert out == "engine 73017ce (dev)\nhtml examples/a.json", out
assert rn.engine_lines({}, "", "")[0] == "engine unknown"

# judge
assert rn.judge(GOOD, -21.3, 54.0) == "CHECK OK: video+audio, 54.02s, mean -21.3 dB"
assert rn.judge(GOOD, None, None).startswith("CHECK OK")
assert "no audio stream" in rn.judge({"streams": [{"codec_type": "video"}], "format": {"duration": "5"}}, None, 5)
assert "no video stream" in rn.judge({"streams": [{"codec_type": "audio"}], "format": {"duration": "5"}}, -20, 5)
assert "length 54.02s vs planned 60.00s" in rn.judge(GOOD, -20, 60.0)
assert "almost silent" in rn.judge(GOOD, -70.0, 54.0)
assert "length unknown" in rn.judge({"streams": [], "format": {}}, None, None)
assert rn.judge(GOOD, -20, 54.5).startswith("CHECK OK")  # inside tolerance


# media_check with a fake runner (no ffmpeg needed)
def fake(probe_out, vol_err):
    def run(cmd, **kw):
        if cmd[0] == "ffprobe":
            return SimpleNamespace(stdout=probe_out, stderr="")
        return SimpleNamespace(stdout="", stderr=vol_err)
    return run


import json  # noqa: E402

ok = rn.media_check("v.mp4", 54.0, run=fake(json.dumps(GOOD), "[Parsed_volumedetect_0] mean_volume: -19.8 dB"))
assert ok == "CHECK OK: video+audio, 54.02s, mean -19.8 dB", ok
quiet = rn.media_check("v.mp4", 54.0, run=fake(json.dumps(GOOD), "mean_volume: -91.0 dB"))
assert quiet.startswith("CHECK WARN") and "silent" in quiet, quiet
broken = rn.media_check("v.mp4", 54.0, run=fake("not json", ""))
assert broken.startswith("CHECK WARN: could not run"), broken


def boom(cmd, **kw):
    raise FileNotFoundError("ffprobe")


assert rn.media_check("v.mp4", 5.0, run=boom).startswith("CHECK WARN: could not run")
print("release_notes OK")
