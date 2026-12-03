"""Prints average times and the ratio T_sequential / T_parallel."""
import csv
from collections import defaultdict

samples = defaultdict(list)
with open("output/timings.csv", newline="") as f:
    for row in csv.DictReader(f):
        key = (row["method"], int(row["p"]), int(row["pr"]))
        samples[key].append(float(row["time_ms"]))

avg = {k: sum(v) / len(v) for k, v in samples.items()}
t_seq = avg[("sequential", 1, 0)]

print(f"{'method':<12}{'p':>4}{'p_r':>5}{'p_w':>5}{'avg ms':>12}{'T_seq/T_par':>14}")
print("-" * 52)
for (method, p, pr), t in avg.items():
    pw = p - pr if method == "parallel" else 0
    print(f"{method:<12}{p:>4}{pr:>5}{pw:>5}{t:>12.3f}{t_seq / t:>14.4f}")
