#!/bin/bash
# Run from the foundation-alpha worktree root, after building historical libraries.
set -eu
B=foundation/direct
U=work/direct
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 RAYON_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
bash $B/build.sh
for h in 0 1 2 3 4 5; do
 test ! -e work/depth/STOP
 $U/teach 24576 8 $((981210+h)) >$U/a.tmp
 mv $U/a.tmp $U/fit$h.txt
 $U/teach 16384 10 $((981310+h)) >$U/a.tmp
 mv $U/a.tmp $U/deep$h.txt
 $U/train 16384 3 220 6 $((h+1)) 0 <$U/deep$h.txt >$U/d$h
done
bash $B/experiments.sh
cat $U/deep0.txt $U/fit0.txt >$U/mix0.txt
for args in 'deep 16384 3' 'mix 40960 3' 'fit 24576 3' 'deep 16384 2';do
 set -- $args
 $U/train "$2" "$3" 220 6 1 0 <"$U/${1}0.txt" >"$U/$1-$3"
 python3 $B/lab4.py c "$1-$3"
done
$U/train 16384 3 220 6 1 2 <$U/deep0.txt >$U/odds
python3 $B/lab4.py c odds
python3 $B/private.py c
python3 $B/freeze.py c
python3 $B/exam.py c hold 981511
python3 $B/exam.py c native 981712
python3 $B/diagnostic.py c
python3 $B/compare.py c
python3 $B/attribution.py c
clang++ -O3 -std=c++17 $B/relabel.cpp -o $U/relabel
$U/relabel <$U/deep0.txt >$U/extra.txt
$U/train 16384 3 220 6 1 0 <$U/extra.txt >$U/extra
python3 $B/scale.py c
bash $B/verify.sh
