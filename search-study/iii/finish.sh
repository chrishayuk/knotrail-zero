#!/bin/bash
set -eu
study=search-study/iii
python3 -Werror "$study/ablation.py"
python3 "$study/witness.py" build
python3 "$study/witness.py"
python3 "$study/reversals.py"
python3 "$study/pool.py" input >work/iii/pool.in
if [ ! -e "$study/records/think/pool.txt" ]; then
  search-study/target/release/search-study iii pool <work/iii/pool.in >work/iii/pool.out
  mv work/iii/pool.out "$study/records/think/pool.txt"
fi
python3 "$study/pool.py"
