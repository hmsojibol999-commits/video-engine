"""Planted faults for preflight.py. Run: python3 scripts/test_preflight.py"""
import json
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import preflight  # noqa: E402

with tempfile.TemporaryDirectory() as tmp:
    root = pathlib.Path(tmp)
    (root / "src/__tests__").mkdir(parents=True)
    (root / "good.py").write_text("x = 1\n")
    (root / "src/__tests__/a.test.ts").write_text("")
    (root / "package.json").write_text(json.dumps({"scripts": {"test": "node --test dist/__tests__/a.test.js"}}))
    assert preflight.run(root, ["good.py"], "0" * 32) == []

    (root / "bad.py").write_text("def f(:\n")
    (root / "bad.sh").write_text("if true; then\n")
    (root / "src/__tests__/b.test.ts").write_text("")
    found = preflight.run(root, ["good.py", "bad.py", "bad.sh"], "abc123")
    assert [f.split(":")[0] for f in found] == ["python", "bash", "package.json test does not list b.test", "job id is not 32 hex characters"], found

print("PASS preflight")
