#!/bin/bash
# Reconstruct the fit on restored pre-study inputs. Never request a new
# exam or read results of this study into the reconstructed project.
set -euo pipefail
cd "$(dirname "$0")/.."
source_root=$PWD
restored=$(cd "$1" && pwd)
mkdir "$restored/recheck"
cd "$restored/recheck"
git clone -q "$restored/build/zero.bundle" zero
cd zero
test "$(git rev-parse HEAD)" = 9cfbc75ba8630a765956cecb479936ee646d22a3
cp -R "$restored/build/.cargo" .
ln -s "$restored/build/vendor" vendor
mkdir work
for folder in adversary continue early-exit specialise; do
  ln -s "$restored/work/$folder" work/
done
# Only the new Rust extension comes from the later working tree.
base=src/bin/zero/retain/consolidate/investigate/capability/specialise/select/evaluate/general/continuation/adversary
cp "$source_root/$base/mod.rs" "$base/"
cp -R "$source_root/$base/achievable" "$base/"
export CARGO_HOME="$restored/recheck/empty-home"
cargo build --release --frozen --bin zero
for step in prepare fit sixth allocate; do
  target/release/zero select --stage "continue-adv-cap-$step" --threads "${THREADS:-3}"
done
shasum -a 256 -c "$source_root/results/achievable/exclusions.sha256"
for name in rules sixth; do
  diff -r "results/achievable/$name" "$source_root/results/achievable/$name"
done
for name in learn gate allocation threshold; do
  for s in 101 102 103 1 2 3; do
    f=results/achievable/$name-$s.txt
    cmp "$f" "$source_root/$f"
  done
done
echo "Recreated all rules, gates, extension columns, training ledgers, allocation and exclusions"
