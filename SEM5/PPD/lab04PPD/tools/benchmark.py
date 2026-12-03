"""Compiles the Java sources, then times sequential vs parallel runs."""
import csv
import filecmp
import os
import subprocess
import sys

RUNS = 10
CONFIGS = [("sequential", 1, 0)] + [
    ("parallel", p, pr) for pr in (2, 3) for p in (4, 8, 16)
]


def run(cmd):
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        sys.exit(f"Command failed: {' '.join(cmd)}\n{res.stderr}")
    return res.stdout.strip()


os.makedirs("output", exist_ok=True)
os.makedirs("build", exist_ok=True)

subprocess.run([sys.executable, os.path.join("tools", "make_input.py")], check=True)

sources = [os.path.join("java", f) for f in os.listdir("java") if f.endswith(".java")]
run(["javac", "-d", "build"] + sources)

# reference answer produced by the sequential version
run(["java", "-cp", "build", "SequentialRunner"])
reference = os.path.join("output", "reference.txt")
if os.path.exists(reference):
    os.remove(reference)
os.rename(os.path.join("output", "Results.txt"), reference)

with open(os.path.join("output", "timings.csv"), "w", newline="") as f:
    out = csv.writer(f)
    out.writerow(["method", "p", "pr", "run", "time_ms"])
    for method, p, pr in CONFIGS:
        for i in range(1, RUNS + 1):
            if method == "sequential":
                ms = run(["java", "-cp", "build", "SequentialRunner"])
            else:
                ms = run(["java", "-cp", "build", "ParallelRunner", str(p), str(pr)])
            same = filecmp.cmp(reference, os.path.join("output", "Results.txt"), shallow=False)
            if not same:
                sys.exit(f"Wrong result for {method} p={p} pr={pr} run={i}")
            out.writerow([method, p, pr, i, ms])
            print(f"{method} p={p} pr={pr} run {i}: {ms} ms")

print("Benchmark finished.")
