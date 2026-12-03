#!/usr/bin/env python3
# usage: cmp.py <dir>  -> checks dir/Numar3.txt == Numar1+Numar2 using Python bigints; exit 0 if OK
import sys
sys.set_int_max_str_digits(0)
d = sys.argv[1]
def rd(p):
    n, s = open(p).read().split(); assert int(n) == len(s), p; return int(s)
a, b, c = rd(f"{d}/Numar1.txt"), rd(f"{d}/Numar2.txt"), rd(f"{d}/Numar3.txt")
ok = a + b == c
print("OK" if ok else "MISMATCH"); sys.exit(0 if ok else 1)
