"""Tiny Kaggle test job: report the machine and write one result file."""
import os
import subprocess

print("cpus:", os.cpu_count())
gpu = subprocess.run("nvidia-smi --query-gpu=name,memory.total --format=csv,noheader", shell=True, capture_output=True, text=True)
print("gpu:", gpu.stdout.strip() or "none")
with open("result.txt", "w") as handle:
    handle.write(f"cpus={os.cpu_count()} gpu={gpu.stdout.strip() or 'none'}\n")
