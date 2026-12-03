#!/bin/bash
# Builds v2 (plain + SSEND), runs all configs 3x, prints table. Run inside WSL from anywhere.
cd "$(dirname "$0")"
mkdir -p out work/v2
mpicxx -std=c++11 -O2 -Wall -Wextra src/v2.cpp -o out/v2 || exit 1
mpicxx -std=c++11 -O2 -Wall -Wextra -DUSE_SSEND src/v2.cpp -o out/v2s || exit 1
[ -x out/seq ] || g++ -std=c++11 -O2 src/seq.cpp -o out/seq
W=work/v2; rm -rf $W/*; 
# edge inputs
mkd(){ mkdir -p $W/src_$1; printf "%s\n%s\n" ${#2} $2 > $W/src_$1/Numar1.txt; printf "%s\n%s\n" ${#3} $3 > $W/src_$1/Numar2.txt; }
mkd carry9 99999999999999999999 1
mkd n1 7 5
mkd n3 999 1
mkd ones 1 1
mkdir -p $W/src_odd $W/src_n1; python3 src/gen.py 1001 997 $W/src_odd 7 >/dev/null
python3 src/gen.py 1 50 $W/src_n1 3 >/dev/null
for t in t1 t4 t5; do mkdir -p $W/src_$t; cp tests/$t/Numar[12].txt $W/src_$t/; done
# config list: name:p
CFG="t1:4 t4:4 t4:8 t4:16 t5:4 t5:8 t5:16 odd:1 odd:2 odd:7 odd:16 n1:3 n1:1 carry9:1 carry9:2 carry9:8 carry9:16 n3:2 n3:8 n3:16 ones:8 ones:1"
printf "%-8s %-6s %3s %10s  %s\n" config build p TIME_MS result | tee $W/results.txt
for bin in v2 v2s; do
 for c in $CFG; do
  n=${c%%:*}; p=${c##*:}
  ts=()
  for r in 1 2 3; do
    D=$W/${bin}_${n}_p${p}_r$r; mkdir -p $D; cp $W/src_$n/Numar[12].txt $D/
    o=$(timeout 60 mpirun --oversubscribe -np $p ./out/$bin $D 2>&1); rc=$?
    ts+=($(echo "$o" | sed -n 's/^TIME_MS //p'))
    [ $rc -ne 0 ] && res=FAIL
  done
  D=$W/${bin}_${n}_p${p}_r3; S=$W/seqref_$n; mkdir -p $S; cp $W/src_$n/Numar[12].txt $S/; ./out/seq $S >/dev/null
  res=MISMATCH
  if python3 src/cmp.py $D | grep -q OK && cmp -s $D/Numar3.txt $S/Numar3.txt; then res=OK; fi
  for r in 1 2; do cmp -s $W/${bin}_${n}_p${p}_r$r/Numar3.txt $S/Numar3.txt || res=MISMATCH; done
  med=$(printf "%s\n" "${ts[@]}" | sort -n | sed -n 2p)
  printf "%-8s %-6s %3s %10s  %s\n" $n $bin $p "${med:-NA}" $res | tee -a $W/results.txt
 done
done
