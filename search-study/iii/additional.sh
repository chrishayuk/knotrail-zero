#!/bin/bash
set -eu
study=search-study/iii
python3 "$study/package.py"
cp work/iii/zero-discovery.zip "$study/zero-discovery.zip"
d=$(mktemp -d)
unzip -q "$study/zero-discovery.zip" -d "$d"
(cd "$d/zero-discovery" && shasum -a 256 -c SHA256SUMS && python3 replay.py)
bash "$study/probe.sh"
python3 "$study/library.py"
python3 "$study/ablation.py"
cargo build --offline --locked --release -j1 --manifest-path search-study/Cargo.toml
python3 "$study/pool.py" input >work/iii/pool.in
if [ ! -e "$study/records/think/pool.txt" ]; then
  search-study/target/release/search-study iii pool <work/iii/pool.in >work/iii/pool.out
  mv work/iii/pool.out "$study/records/think/pool.txt"
fi
python3 "$study/pool.py"
