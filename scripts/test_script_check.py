import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from script_check import coverage, placeholders, sentences, report_lines

fails = 0


def check(label, cond):
    global fails
    print(("PASS " if cond else "FAIL ") + label)
    if not cond:
        fails += 1


S = "Never give up. Every day is a new start! Do you believe it?"
check("sentences split", len(sentences(S)) == 3)
check("newline also splits", len(sentences("one two\nthree four")) == 2)
c = coverage(S, "Never give up. Every day is a new start! Do you believe it?")
check("all spoken = no missing", c["missing"] == [] and c["total"] == 3 and c["spoken_only"] == 3)
c = coverage(S, "Never give up. Every day is a new start!")
check("dropped sentence found", c["missing"] == ["Do you believe it?"])
c = coverage(S, "Never give up. Every day is a new start!", "Do you believe it")
check("covered by on-screen text", c["missing"] == [] and c["spoken_only"] == 2)
c = coverage("The quick brown fox jumps over the lazy dog today.", "The quick brown fox jumps over the lazy dog")
check("one word short of 10 still covered (>=80%)", c["missing"] == [])
c = coverage("The quick brown fox jumps over the lazy dog today.", "The quick brown fox")
check("half the sentence = missing", len(c["missing"]) == 1)
check("empty script: 0 total", coverage("", "x")["total"] == 0)
check("None script/spoken: 0 total, no crash", coverage(None, None, None)["total"] == 0)
check("Bangla sentence covered", coverage("\u0986\u09ae\u09bf \u09ad\u09be\u09b2\u09cb \u0986\u099b\u09bf\u0964", "\u0986\u09ae\u09bf \u09ad\u09be\u09b2\u09cb \u0986\u099b\u09bf")["missing"] == [])

ph = dict(placeholders(["Lorem ipsum dolor", "Score: undefined", "NaN%", "Hello {{name}}", "TODO fix", "test", "[object Object]", "Fine title", "The latest news", "A nullable value"]))
check("lorem found", "Lorem ipsum dolor" in ph)
check("undefined found", "Score: undefined" in ph)
check("NaN found", "NaN%" in ph)
check("template tag found", "Hello {{name}}" in ph)
check("TODO found", "TODO fix" in ph)
check("lone 'test' found", "test" in ph)
check("[object Object] found", "[object Object]" in ph)
check("normal text clean", "Fine title" not in ph and "The latest news" not in ph and "A nullable value" not in ph)
check("'test' inside a real sentence is fine", placeholders(["This is a test of courage"]) == [])
l = report_lines(S, "Never give up.", "", ["Fine"])
check("report says MISSING", "MISSING" in l[0] and l[1].endswith("none"))
l = report_lines("", "", "", ["undefined"])
check("no script: only placeholder line", len(l) == 1 and "undefined" in l[0])
print("ALL PASS" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
