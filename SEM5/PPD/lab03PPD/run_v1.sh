#!/bin/bash
# Builds v1 / v1+Ssend / v1_opt (+ssend) and runs all configurations (median of 3). Run inside WSL.
cd "$(dirname "$0")"
mkdir -p out work/v1 work/v1_seq
FL="-std=c++11 -O2 -Wall -Wextra"
g++ -std=c++11 -O2 -o out/seq src/seq.cpp || exit 1
mpicxx $FL -o out/v1 src/v1.cpp || exit 1
mpicxx $FL -DUSE_SSEND -o out/v1_ssend src/v1.cpp || exit 1
mpicxx $FL -o out/v1_opt src/v1_opt.cpp || exit 1
mpicxx $FL -DUSE_SSEND -o out/v1_opt_ssend src/v1_opt.cpp || exit 1

# inputs: required tests copied from tests/, edge tests generated
rm -rf work/v1/* work/v1_seq/*
for t in t1 t2 t3; do cp -r tests/$t work/v1/$t; done
mk() { mkdir -p work/v1/$1; printf "$2\n$3\n" > work/v1/$1/Numar1.txt; printf "$4\n$5\n" > work/v1/$1/Numar2.txt; }
mk e_carry 5 99999 1 1            # 99999+1 -> 100000 (new digit)
mk e_one 1 7 1 5                   # N1=N2=1
mk e_one9 1 9 1 9
mk e_lz 6 000123 4 0999            # leading zeros in inputs
mk e_zero 1 0 1 0
mkdir -p work/v1/e_ndiv; python3 src/gen.py 1003 997 work/v1/e_ndiv 7        # N not divisible by p-1
mkdir -p work/v1/e_small; python3 src/gen.py 7 3 work/v1/e_small 3            # N < workers for p=17
mkdir -p work/v1/e_nines
python3 -c "
n=5000
open('work/v1/e_nines/Numar1.txt','w').write(f'{n}\n'+'9'*n+'\n')
open('work/v1/e_nines/Numar2.txt','w').write('1\n1\n')"
mkdir -p work/v1/e_ripple
python3 -c "
n=4000
open('work/v1/e_ripple/Numar1.txt','w').write(f'{n}\n'+'4'+'9'*(n-2)+'5\n')   # long run of 9s, carry rippling across chunks
open('work/v1/e_ripple/Numar2.txt','w').write(f'{n}\n'+'1'+'0'*(n-2)+'5\n')"
for t in work/v1/*; do cp -r $t work/v1_seq/; done
for t in work/v1_seq/*; do ./out/seq $t > /dev/null; done

median() { sort -n | sed -n 2p; }
run() { # prog dir p -> prints median TIME_MS, sets STATUS
  local prog=$1 t=$2 np=$3 times="" st=OK
  for r in 1 2 3; do
    local o; o=$(timeout 120 mpirun --oversubscribe -np $np ./out/$prog work/v1/$t 2>&1)
    local ms; ms=$(echo "$o" | sed -n 's/^TIME_MS //p')
    if [ -z "$ms" ]; then st=FAIL; ms=0; fi
    times="$times$ms\n"
    [ "$(python3 src/cmp.py work/v1/$t)" = OK ] || st=MISMATCH
    cmp -s work/v1/$t/Numar3.txt work/v1_seq/$t/Numar3.txt || st=MISMATCH
  done
  MS=$(printf "$times" | median); STATUS=$st
}
CONFIGS="t1:5 t2:5 t2:9 t2:17 t3:5 t3:9 t3:17"
EDGE="e_carry:2 e_carry:3 e_one:2 e_one:5 e_one9:3 e_lz:3 e_zero:4 e_ndiv:2 e_ndiv:3 e_ndiv:7 e_ndiv:17 e_small:17 e_nines:5 e_nines:17 e_ripple:9 e_ripple:17"
printf "%-10s %3s | %10s %10s %10s %10s | %s\n" test p v1 v1_ssend v1_opt v1_opt_ss status
ALL=OK
for c in $CONFIGS $EDGE; do
  t=${c%%:*}; np=${c##*:}; row=""; s=OK
  for prog in v1 v1_ssend v1_opt v1_opt_ssend; do
    run $prog $t $np; row="$row $(printf '%10s' $MS)"; [ $STATUS = OK ] || s=$STATUS
  done
  [ $s = OK ] || ALL=FAIL
  printf "%-10s %3s |%s | %s\n" $t $np "$row" $s
done
echo "ALL: $ALL"
