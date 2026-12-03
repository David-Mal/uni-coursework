# Generates data/project1.txt ... data/project10.txt
# 300 students, each file has between 250 and 300 lines "id grade".
# About 1% of the grades are -1 (improper AI use).
import os
import random

random.seed(5)
os.makedirs("data", exist_ok=True)

for p in range(1, 11):
    ids = random.sample(range(1, 301), random.randint(250, 300))
    with open(f"data/project{p}.txt", "w", newline="\n") as f:
        for i in ids:
            grade = -1 if random.random() < 0.01 else random.randint(1, 10)
            f.write(f"{i} {grade}\n")

print("Data generated in data/")
