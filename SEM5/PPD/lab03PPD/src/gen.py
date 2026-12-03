#!/usr/bin/env python3
# usage: gen.py <N1> <N2> <outdir> [seed]   -> writes outdir/Numar1.txt, Numar2.txt
import sys, random
n1, n2, d = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
random.seed(int(sys.argv[4]) if len(sys.argv) > 4 else 1)
def num(n):
    return str(random.randint(1, 9)) + ''.join(random.choice('0123456789') for _ in range(n - 1))
for name, n in (("Numar1.txt", n1), ("Numar2.txt", n2)):
    with open(f"{d}/{name}", "w") as f: f.write(f"{n}\n{num(n)}\n")
