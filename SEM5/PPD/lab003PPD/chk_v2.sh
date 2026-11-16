#!/bin/bash
cd "$(dirname "$0")"
mkdir -p /tmp/chk2 && rm -rf /tmp/chk2/* && cp -r tests/* /tmp/chk2/
mpicxx -std=c++11 -O2 -o /tmp/chk2/v2 src/v2.cpp 2>/dev/null || exit 1
for spec in "t1 4" "t4 8" "t5 16" "t2 5"; do set -- $spec
  cp -r /tmp/chk2/$1 /tmp/chk2/s_$1; ./out/seq /tmp/chk2/s_$1 >/dev/null
  timeout 60 mpirun --oversubscribe -np $2 /tmp/chk2/v2 /tmp/chk2/$1 | tr '\n' ' '
  python3 src/cmp.py /tmp/chk2/$1; cmp /tmp/chk2/$1/Numar3.txt /tmp/chk2/s_$1/Numar3.txt && echo "$1 p=$2 identical"
done
