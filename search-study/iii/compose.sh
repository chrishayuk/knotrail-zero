#!/bin/bash
set -eu
bin=search-study/target/release/search-study
cargo test --offline -j1 --manifest-path search-study/Cargo.toml --release rediscovered_layout
cargo build --locked --offline -j1 --manifest-path search-study/Cargo.toml --release
"$bin" relations bins >work/iii/bins.txt
for s in a b c validate; do
  f=work/iii/$s.features
  awk -v k="$s" '$1==k {print $2}' work/iii/all.txt > "$f.in"
  "$bin" relations evidence <"$f.in" >"$f"
done
python3 search-study/iii/compose.py fit validate
