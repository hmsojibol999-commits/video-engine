"""Run one Kaggle action with the official CLI (env ACTION, SCRIPT, SITE_DIR, GPU, SLUG, JOB_ID).

Writes out/report.txt; for a finished run, its output files go to out/files/.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

OUT = Path("out")
MAX_BYTES = 200 * 1024 * 1024
lines = []


def kaggle(*args):
    done = subprocess.run(["kaggle", *args], capture_output=True, text=True, timeout=600)
    text = (done.stdout + done.stderr).strip()
    lines.append(f"$ kaggle {' '.join(args[:2])}\n{text[-2500:]}")
    return done.returncode, text


def main():
    action = os.environ["ACTION"]
    user = os.environ.get("KAGGLE_USERNAME", "").strip()
    if not os.environ.get("KAGGLE_API_TOKEN") or not user:
        sys.exit("Repository secrets KAGGLE_API_TOKEN and KAGGLE_USERNAME are not both set")
    if action == "quota":
        code, _ = kaggle("quota")
        return code
    if action == "run":
        root = Path(os.environ["SITE_DIR"]).resolve()
        script = (root / os.environ["SCRIPT"]).resolve()
        if not script.is_relative_to(root) or not script.is_file() or script.suffix != ".py":
            sys.exit("script must be a .py file in the repo")
        gpu = os.environ.get("GPU") == "true"
        slug = "dv-" + os.environ["JOB_ID"][:12]
        push = OUT / "push"
        push.mkdir(parents=True)
        shutil.copy(script, push / "main.py")
        meta = {"id": f"{user}/{slug}", "title": slug, "code_file": "main.py", "language": "python", "kernel_type": "script",
                "is_private": True, "enable_gpu": gpu, "enable_internet": True}
        (push / "kernel-metadata.json").write_text(json.dumps(meta))
        code, text = kaggle("kernels", "push", "-p", str(push), *(["--acc", "NvidiaTeslaT4"] if gpu else []))
        lines.append(f"slug={slug} accelerator={'gpu' if gpu else 'cpu'}")
        return 1 if code or "error" in text.lower() else 0
    if action == "status":
        slug = os.environ.get("SLUG", "")
        if not re.fullmatch(r"dv-[a-f0-9]{12}", slug):
            sys.exit("Give the slug returned by run")
        code, text = kaggle("kernels", "status", f"{user}/{slug}")
        if not code and re.search(r"complete|error", text, re.I):
            files = OUT / "files"
            files.mkdir(parents=True)
            kaggle("kernels", "output", f"{user}/{slug}", "-p", str(files))
            total = 0
            for n, path in enumerate(sorted(p for p in files.rglob("*") if p.is_file())):
                total += path.stat().st_size
                if path.suffix == ".log":
                    lines.append(f"--- log tail ---\n{path.read_text(errors='replace')[-2500:]}")
                elif n < 20 and total <= MAX_BYTES:
                    (OUT / "assets").mkdir(exist_ok=True)
                    shutil.copy(path, OUT / "assets" / path.name)
        return code
    sys.exit("action must be quota, run or status")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    try:
        result = main()
    except SystemExit as error:
        lines.append(str(error))
        result = 1
    except Exception as error:
        lines.append(f"{type(error).__name__}: {error}")
        result = 1
    report = f"ok={not result}\n" + "\n".join(lines)
    (OUT / "report.txt").write_text(report[:20000], encoding="utf-8")
    print(report)
