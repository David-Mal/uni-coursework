# Compiles the code, runs every configuration RUNS times, checks the result
# against the sequential one and prints the average time and the speedup.
import filecmp
import os
import subprocess
import sys

RUNS = 10


def java(*args):
    r = subprocess.run(["java", "-cp", "build", *args], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(r.stderr)
    return float(r.stdout.strip())


def same_as_reference():
    return (filecmp.cmp("output/Results.txt", "output/ref_Results.txt", shallow=False)
            and filecmp.cmp("output/Cheaters.txt", "output/ref_Cheaters.txt", shallow=False))


os.makedirs("build", exist_ok=True)
os.makedirs("output", exist_ok=True)

subprocess.run([sys.executable, "scripts/generate_data.py"], check=True)
sources = ["src/" + f for f in os.listdir("src") if f.endswith(".java")]
subprocess.run(["javac", "-d", "build", *sources], check=True)

# reference result
java("Sequential")
os.replace("output/Results.txt", "output/ref_Results.txt")
os.replace("output/Cheaters.txt", "output/ref_Cheaters.txt")

seq = sum(java("Sequential") for _ in range(RUNS)) / RUNS

lines = ["config,MAX,pr,pw,avg_ms,speedup", f"sequential,-,-,-,{seq:.3f},1.000"]
print(f"{'MAX':>4} {'pr':>3} {'pw':>3} {'avg ms':>9} {'Tseq/Tpar':>9}")
print(f"{'seq':>12} {seq:9.3f} {1:9.3f}")

for mx in (20, 50):
    for pr in (2, 4, 6):
        for pw in (2, 4, 12):
            total = 0
            for _ in range(RUNS):
                total += java("Parallel", str(pr), str(pw), str(mx))
                if not same_as_reference():
                    sys.exit(f"WRONG RESULT for MAX={mx} pr={pr} pw={pw}")
            avg = total / RUNS
            lines.append(f"parallel,{mx},{pr},{pw},{avg:.3f},{seq / avg:.3f}")
            print(f"{mx:>4} {pr:>3} {pw:>3} {avg:9.3f} {seq / avg:9.3f}")

with open("output/times.csv", "w") as f:
    f.write("\n".join(lines) + "\n")

print("All results are correct. Times saved in output/times.csv")
