#!/bin/bash
cd "$(dirname "$0")"
g++ -std=c++11 -O2 -o out/seq src/seq.cpp || exit 1
for t in t1 t2 t3 t4 t5; do ./out/seq tests/$t; python3 src/cmp.py tests/$t; done
