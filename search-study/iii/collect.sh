#!/bin/bash
set -eu
bin=search-study/target/release/search-study
cargo build --release --offline --locked -j1 --manifest-path search-study/Cargo.toml
python3 search-study/iii/panels.py > work/iii/panels.log
if [ ! -f work/iii/all.txt ]; then
  "$bin" iii sample 16000 > work/iii/all.tmp
  mv work/iii/all.tmp work/iii/all.txt
fi
for stage in a b c validate; do
  out=work/iii/$stage.train
  if [ ! -f "$out" ]; then
    awk -v k="$stage" '$1==k {print $2}' work/iii/all.txt > "$out.in"
    "$bin" iii traces 2 6 < "$out.in" > "$out.part"
    mv "$out.part" "$out"
    date -u
    wc -l "$out"
  fi
done
