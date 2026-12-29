#!/bin/bash
# Reproduce in a separate checkout with the first Direct study's external assets.
set -euo pipefail
cd "$(dirname "$0")/.."
root=results/objectives
lab=work/objectives
mkdir -p "$lab" work/zero-iii
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1
cargo build --locked --offline --release --example direct_games --example direct_features \
  --example challenge --example action_values --example objective_fit --example objective_depth \
  --example objective_diagnostic --example objective_proof
for seed in 301001 301002 301003; do
  if ! test -f "work/zero-iii/path-$seed.txt"; then
    target/release/examples/direct_games "$seed" > "work/zero-iii/path-$seed.txt"
  fi
done
grep '/path-' results/zero-iii/rebuild.sha256 | shasum -a 256 -c -
python3 scripts/objective_starts.py
for seed in 301001 301002 301003; do
  target/release/examples/action_values "$seed" > "$lab/q-$seed.txt"
done
shasum -a 256 -c "$root/evidence.sha256"
for seed in 301001 301002 301003; do
  target/release/examples/objective_fit "$seed" > "$lab/fit-$seed.log"
done
python3 scripts/objective_freeze.py
shasum -a 256 -c "$root/students.sha256"
# No fitted model is updated after this boundary.
python3 neural/objective_exam.py
target/release/examples/objective_proof > "$lab/proofs.txt"
cmp "$lab/proofs.txt" "$root/proofs.txt"
target/release/examples/objective_depth > "$lab/depth.txt"
cmp "$lab/depth.txt" "$root/depth.txt"
python3 scripts/objective_diagnostic.py
python3 scripts/objective_mask.py
python3 scripts/objective_depth.py
python3 scripts/objective_report.py
python3 scripts/objective_plot.py
shasum -a 256 -c "$root/freeze.sha256"
