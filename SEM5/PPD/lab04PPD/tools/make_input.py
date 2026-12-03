"""Creates data/project1.txt .. data/project10.txt for 100 students."""
import os
import random

STUDENTS = 100
PROJECTS = 10

os.makedirs("data", exist_ok=True)
rng = random.Random(42)

for n in range(1, PROJECTS + 1):
    # between 70 and 100 students submitted this project (ids unique per file)
    submitted = rng.sample(range(1, STUDENTS + 1), rng.randint(70, 100))
    with open(os.path.join("data", f"project{n}.txt"), "w", newline="\n") as f:
        for sid in submitted:
            f.write(f"{sid} {rng.randint(1, 10)}\n")

print("Input files created in ./data")
