"""Tests for ear_levels on tones made by ffmpeg (known levels)."""
import pathlib
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import ear_levels as ear  # noqa: E402


def tone(path, parts):
    expr = "0"
    start = 0
    for seconds, amp in parts:
        expr += f"+{amp}*sin(2*PI*200*t)*gte(t,{start})*lt(t,{start + seconds})"
        start += seconds
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                    f"aevalsrc='{expr}':s=48000:d={start}", str(path)], check=True)


with tempfile.TemporaryDirectory() as tmp:
    step, flat = pathlib.Path(tmp) / "step.wav", pathlib.Path(tmp) / "flat.wav"
    tone(step, [(8, 0.4), (8, 0.1)])
    tone(flat, [(16, 0.2)])
    a = ear.stats(ear.decode(step, 1, 3), "one two three")
    b = ear.stats(ear.decode(step, 10, 3))
    assert abs((a["level_db"] - b["level_db"]) - 12.0) < 0.5, (a, b)
    assert abs(a["pitch_hz"] - 200) < 5, a
    assert abs(a["words_per_s"] - 1.0) < 0.1, a
    found = ear.jumps(ear.short_term(step))
    assert len(found) == 1 and found[0]["change_lu"] < -6 and 6 <= found[0]["at"] <= 10, found
    assert ear.jumps(ear.short_term(flat)) == []
print("ear_levels ok")
