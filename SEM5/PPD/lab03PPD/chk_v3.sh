#!/bin/bash
cd "$(dirname "$0")"
mkdir -p /tmp/chk3 && rm -rf /tmp/chk3/* && cp -r tests/* /tmp/chk3/
mpicxx -std=c++11 -O2 -o /tmp/chk3/v3 src/v3.cpp 2>/dev/null || exit 1
for spec in "t1 5" "t2 9" "t3 17" "t3 5"; do set -- $spec
  cp -r /tmp/chk3/$1 /tmp/chk3/s_$1; ./out/seq /tmp/chk3/s_$1 >/dev/null
  timeout 60 mpirun --oversubscribe -np $2 /tmp/chk3/v3 /tmp/chk3/$1 | tr '\n' ' '
  python3 src/cmp.py /tmp/chk3/$1; cmp /tmp/chk3/$1/Numar3.txt /tmp/chk3/s_$1/Numar3.txt && echo "$1 p=$2 identical"
done
