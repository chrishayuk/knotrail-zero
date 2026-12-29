#!/bin/bash
set -eu
cargo build --locked --release --offline -j1 --manifest-path search-study/Cargo.toml
for s in fresh shift verify; do
  f=work/iii/$s.features
  awk -v k="$s" '$1==k {print $2}' work/iii/all.txt > "$f.in"
  search-study/target/release/search-study relations evidence <"$f.in" > "$f"
done
python3 search-study/iii/qualify.py qualify proof duel panel
