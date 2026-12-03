#!/bin/bash
# Builds seq + v3, runs all configs 3 times (median TIME_MS), prints a table.
cd "$(dirname "$0")"
W=work/v3
mkdir -p out $W docs
g++ -std=c++11 -O2 -o out/seq src/seq.cpp || exit 1
mpicxx -std=c++11 -O2 -Wall -Wextra -o out/v3 src/v3.cpp || exit 1
MPI="mpirun --oversubscribe"
mk() { # name digits1 digits2
  mkdir -p $W/in/$1; printf "%s\n%s\n" ${#2} "$2" > $W/in/$1/Numar1.txt; printf "%s\n%s\n" ${#3} "$3" > $W/in/$1/Numar2.txt; }
rm -rf $W/in $W/run $W/ref; mkdir -p $W/in
for t in t1 t2 t3; do mkdir -p $W/in/$t; cp tests/$t/Numar1.txt tests/$t/Numar2.txt $W/in/$t/; done
mk e_n1 5 7
mk e_n3 123 999
mk e_nines 99999999999 1
mk e_nines2 1 99999999999
mk e_n17 12345678901234567 98765432109876543
mk e_zero 0 0
mk e_carrychain 9999999999999999999999 1
mkdir -p $W/in/e_r1 $W/in/e_r2; python3 src/gen.py 1000 777 $W/in/e_r1 5 >/dev/null 2>&1
python3 src/gen.py 12345 12345 $W/in/e_r2 7 >/dev/null 2>&1
# reference outputs
for t in $(ls $W/in); do mkdir -p $W/ref/$t; cp $W/in/$t/Numar*.txt $W/ref/$t/; ./out/seq $W/ref/$t >/dev/null; done
printf "%-10s %3s %10s %s\n" config p TIME_MS result
FAIL=0
run_cfg() { # name p reps extra-mpi-args
  local t=$1 p=$2 reps=${3:-3} extra="$4" times=() res=OK
  for ((r=0;r<reps;r++)); do
    rm -rf $W/run/$t; mkdir -p $W/run/$t; cp $W/in/$t/Numar[12].txt $W/run/$t/
    out=$(timeout 60 $MPI $extra -np $p ./out/v3 $W/run/$t 2>&1) || { res="FAIL(rc)"; }
    tm=$(echo "$out" | sed -n 's/^TIME_MS //p')
    times+=(${tm:-0})
    python3 src/cmp.py $W/run/$t >/dev/null || res=MISMATCH
    cmp -s $W/run/$t/Numar3.txt $W/ref/$t/Numar3.txt || res=MISMATCH
  done
  [ "$res" = OK ] || FAIL=1
  med=$(printf "%s\n" "${times[@]}" | sort -n | sed -n "$(( (reps+1)/2 ))p")
  printf "%-10s %3s %10s %s\n" "$t$([ -n "$extra" ] && echo '*')" $p $med $res
}
run_cfg t1 5
for t in t2 t3; do for p in 5 9 17; do run_cfg $t $p; done; done
for t in $(ls $W/in | grep '^e_'); do for p in 2 3 5 8; do run_cfg $t $p 3; done; done
run_cfg t1 5 20            # stress
run_cfg t3 17 5 "--mca btl_vader_single_copy_mechanism none"
run_cfg t1 5 5 "--mca btl self,tcp"
[ $FAIL = 0 ] && echo "ALL OK" || echo "SOME FAILED"
