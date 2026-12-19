#!/usr/bin/env python3
"""Guards against past mistakes. Run before committing code.

  python3 scripts/preflight.py [FILE ...] [--job-id ID]

No FILE: files changed against HEAD (plus untracked). Exit 1 on any finding.
"""
import json
import pathlib
import re
import subprocess
import sys

JOB_ID = re.compile(r"[0-9a-f]{32}")


def changed(root):
    out = []
    for cmd in (["git", "diff", "--name-only", "HEAD"], ["git", "ls-files", "--others", "--exclude-standard"]):
        out += subprocess.run(cmd, cwd=root, capture_output=True, text=True, check=True).stdout.split("\n")
    return [f for f in out if f]


def check_syntax(root, files):
    found = []
    for name in files:
        path = root / name
        if not path.is_file():
            continue
        if path.suffix == ".py":
            try:
                compile(path.read_bytes(), name, "exec")
            except (SyntaxError, ValueError) as e:
                found.append(f"python: {name}: {e}")
        elif path.suffix == ".sh":
            r = subprocess.run(["bash", "-n", str(path)], capture_output=True, text=True)
            if r.returncode:
                found.append(f"bash: {name}: {r.stderr.strip()}")
    return found


def check_test_list(root):
    package = root / "package.json"
    if not package.is_file():
        return []
    command = json.loads(package.read_text()).get("scripts", {}).get("test", "")
    listed = command.split()
    return [
        f"package.json test does not list {path.stem}"
        for path in sorted(root.glob("src/__tests__/*.test.ts"))
        if not any(word.endswith(f"/{path.stem}.js") or "*" in word for word in listed)
    ]


def run(root, files, job_id=None):
    found = check_syntax(root, files) + check_test_list(root)
    if job_id is not None and not JOB_ID.fullmatch(job_id):
        found.append(f"job id is not 32 hex characters: {job_id}")
    return found


def main(argv):
    args, job_id = list(argv), None
    if "--job-id" in args:
        i = args.index("--job-id")
        job_id = args[i + 1] if i + 1 < len(args) else ""
        del args[i:i + 2]
    root = pathlib.Path(__file__).resolve().parent.parent
    found = run(root, args or changed(root), job_id)
    print("\n".join(found) if found else "preflight OK")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
