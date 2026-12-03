#!/bin/bash
cd "$(dirname "$0")"
mkdir -p /tmp/chk1 && rm -rf /tmp/chk1/* && cp -r tests/* /tmp/chk1/
mpicxx -std=c++11 -O2 -o /tmp/chk1/v1 src/v1.cpp 2>/dev/null || exit 1
for spec in "t1 5" "t2 9" "t3 17" "t3 5"; do set -- $spec
  cp -r /tmp/chk1/$1 /tmp/chk1/s_$1; ./out/seq /tmp/chk1/s_$1 >/dev/null
  timeout 60 mpirun --oversubscribe -np $2 /tmp/chk1/v1 /tmp/chk1/$1 | tr '\n' ' '
  python3 src/cmp.py /tmp/chk1/$1; cmp /tmp/chk1/$1/Numar3.txt /tmp/chk1/s_$1/Numar3.txt && echo "$1 p=$2 identical"
done
for flag in "-DUSE_SSEND" "-DUSE_SSEND -DV1_OPT"; do
 mpicxx -std=c++11 -O2 $flag -o /tmp/chk1/vx src/v1.cpp 2>/dev/null
 for spec in "t1 5" "t2 17" "t3 9"; do set -- $spec
  rm -rf /tmp/chk1/y; cp -r /tmp/chk1/$1 /tmp/chk1/y
  timeout 60 mpirun --oversubscribe -np $2 /tmp/chk1/vx /tmp/chk1/y >/dev/null
  python3 src/cmp.py /tmp/chk1/y | tr '\n' ' '; cmp /tmp/chk1/y/Numar3.txt /tmp/chk1/s_$1/Numar3.txt && echo "[$flag] $1 p=$2 identical"
 done
done
