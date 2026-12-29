#!/bin/bash
# Run only from a clean copy of this study with the public assessment assets installed.
set -euo pipefail
cd "$(dirname "$0")/.."
root=results/zero-iii
lab=work/zero-iii
mkdir -p "$lab"
cargo build --offline --locked --release --example challenge --example direct_games --example direct_features --example direct_fit --example direct_retention
# Training has no access path to assessment code.
for seed in 301001 301002 301003; do
  target/release/examples/direct_games "$seed" > "$lab/path-$seed.txt"
done
for seed in 301001 301002 301003; do
  target/release/examples/direct_fit "$seed" > "$lab/dev-$seed.txt"
done
shasum -a 256 -c "$root/rebuild.sha256"
python3 scripts/direct-freeze.py
# External comparisons start only after freeze.
python3 scripts/direct-solve.py
python3 neural/direct_gap.py --replay
python3 scripts/direct-capacity.py
for seed in 301001 301002 301003; do python3 scripts/direct-transfer.py "$seed"; done
python3 scripts/direct-witness.py
python3 neural/direct_exam.py panels
python3 neural/direct_exam.py matches
target/release/examples/direct_retention > "$lab/guarantees.txt"
cmp "$lab/guarantees.txt" "$root/guarantees.txt"
python3 scripts/direct-report.py
shasum -a 256 -c "$root/freeze.sha256"
