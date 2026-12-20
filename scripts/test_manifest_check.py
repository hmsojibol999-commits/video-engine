import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from manifest_check import resolve, parse_report_lines, check, text_of

fails = 0


def check_(label, cond):
    global fails
    print(("PASS " if cond else "FAIL ") + label)
    if not cond:
        fails += 1


timings = [{"start": 0.35, "end": 3.0, "words": [{"text": "Stop", "start": 0.35, "end": 0.8}, {"text": "saying", "start": 0.9, "end": 1.4}, {"text": "very", "start": 1.5, "end": 1.9}]},
           {"start": 4.0, "end": 6.0, "words": []}]
check_("resolve a word start", resolve({"voice": 0, "word": 2}, timings) == (1.5, ""))
check_("missing word times use the line start", resolve({"voice": 1, "word": 0}, timings)[0] == 4.0)
check_("bad line is reported", resolve({"voice": 5, "word": 0}, timings)[0] is None)
check_("bad word is reported", resolve({"voice": 0, "word": 9}, timings)[0] is None)
check_("no anchor", resolve(None, timings) == (None, "no anchor"))

rep = parse_report_lines("duration=42.10s\nvoice[0] 0.35-3.00s words=3\nvoice[1] 4.00-6.20s words=5\nsome other line")
check_("report lines parsed", rep["total"] == 42.1 and len(rep["timings"]) == 2 and rep["timings"][1]["end"] == 6.2)

manifest = {"planned_total": 40.0,
            "voice": [{"i": 0, "expect_start": 0.35, "expect_end": 3.1}, {"i": 1, "expect_start": 4.0, "expect_end": 5.0}, {"i": 2, "expect_start": 8.0}],
            "scenes": [{"id": "s1",
                        "text": [{"text": "VERY", "at": 1.0, "anchor": {"voice": 0, "word": 2}}],
                        "motion": [{"what": "push", "at": 1.0, "anchor": {"voice": 0, "word": 2}}],
                        "sfx": [{"name": "whoosh", "anchor": {"voice": 0, "word": 2}, "lead": 0.18},
                                {"name": "pop", "anchor": {"voice": 0, "word": 1}},
                                {"name": "ding", "anchor": {"voice": 0, "word": 0}},
                                {"name": "zap", "anchor": {"voice": 0, "word": 40}}]}]}
timeline = {"timings": timings, "total": 42.1,
            "cues": [{"at": 1.0, "name": "whoosh"}, {"at": 0.9, "name": "pop"}]}
res = check(manifest, timeline)
check_("voice end 1 differs by more than the tolerance", any("voice[1] end" in v for v in res["voice"]))
check_("voice within tolerance is not listed", not any("voice[0]" in v for v in res["voice"]))
check_("total difference listed", res["total"] and "+2.10" in res["total"])
check_("voice line missing from the render is a problem", any("voice line 2" in p for p in res["problems"]))
check_("text off its word is listed", any("text 'VERY'" in a for a in res["anchored"]))
check_("motion off its word is listed", any("motion 'push'" in a for a in res["anchored"]))
moves = {m["name"]: m for m in res["sfx_moves"]}
check_("whoosh moves to word start minus lead", moves["whoosh"]["should_start"] == 1.32 and moves["whoosh"]["now"] == 1.0)
check_("pop already on its word is not moved", "pop" not in moves)
check_("sfx with no cue in the render is a problem", any("sfx ding" in p for p in res["problems"]))
check_("bad word anchor is a problem", any("sfx zap" in p for p in res["problems"]))
check_("text names the moves", "should start 1.32 s" in text_of(res))

res2 = check(manifest, dict(rep))
check_("without cues the target is given and 'now' unknown", all(m["now"] is None for m in res2["sfx_moves"]) and len(res2["sfx_moves"]) >= 1)
agree = {"planned_total": 3.0, "voice": [{"i": 0, "expect_start": 0.35}]}
check_("agreeing plan says so", "agree" in text_of(check(agree, {"timings": timings, "total": 3.1, "cues": []})))

real = "duration=2.73s\nvoice[0] 0.35-1.74s words=3\n--- sound sync ---\nsfx pop       start   0.40s  loudest   0.42s  lag 0.02s\nsfx pop       start   0.82s  loudest   0.84s  lag 0.02s\nsfx whoosh    start   1.21s  loudest   1.40s  lag 0.19s\nworst lag 0.19s"
rep2 = parse_report_lines(real)
check_("sfx lines of the report become cues", rep2["cues"] == [{"name": "pop", "at": 0.4}, {"name": "pop", "at": 0.82}, {"name": "whoosh", "at": 1.21}])
res3 = check({"scenes": [{"id": "s1", "sfx": [{"name": "whoosh", "anchor": {"voice": 0, "word": 2}}], "motion": [{"what": "push", "at": 1.0, "anchor": {"voice": 0, "word": 2}}]}]}, rep2)
check_("word anchor without word times is UNSURE, not moved", not res3["sfx_moves"] and not res3["anchored"] and sum("UNSURE" in q for q in res3["problems"]) == 2)
res4 = check({"scenes": [{"id": "s1", "sfx": [{"name": "pop", "anchor": {"voice": 0, "word": 0}}]}]}, rep2)
check_("word 0 with a cue near the line start is not moved", not res4["sfx_moves"] and not res4["problems"])

print("FAILS:", fails)
sys.exit(1 if fails else 0)
