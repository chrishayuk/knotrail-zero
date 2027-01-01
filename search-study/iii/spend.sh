#!/bin/bash
set -eu
bin=search-study/target/release/search-study
python3 search-study/iii/spend.py fit
for stage in fresh shift exam; do
  out=work/iii/$stage.train
  if [ ! -f "$out" ]; then
    n=6
    if [ "$stage" = exam ]; then
        python3 -c 'import json;print("\n".join(r["moves"] for r in json.load(open("work/crossover/pons.json"))["positions"]))' > "$out.in"
        n=0
    else
        awk -v k="$stage" '$1==k {print $2}' work/iii/all.txt > "$out.in"
    fi
    "$bin" iii traces 2 "$n" < "$out.in" > "$out.part"
    mv "$out.part" "$out"
    date -u
  fi
done
python3 search-study/iii/spend.py assess
