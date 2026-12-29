#!/bin/bash
# Run in a separate clean checkout with the documented assessment assets installed.
set -euo pipefail
cd "$(dirname "$0")/.."
root=results/structure
lab=work/structure
mkdir -p "$lab" work/zero-iii
cargo build --offline --locked --release --example challenge --example direct_games \
  --example direct_features --example direct_fit --example structure_fit \
  --example structure_families --example structure_proof
for seed in 301001 301002 301003; do
  if ! test -f "work/zero-iii/path-$seed.txt"; then
    target/release/examples/direct_games "$seed" > "work/zero-iii/path-$seed.txt"
  fi
  if ! test -f "work/zero-iii/visits-half-$seed.model"; then
    target/release/examples/direct_fit "$seed" > "$lab/dev-$seed.txt"
  fi
done
grep -E '/(path|visits-half)-' results/zero-iii/rebuild.sha256 | shasum -a 256 -c -
python3 scripts/structure-starts.py
target/release/examples/structure_families > "$lab/paths.txt"
cmp "$lab/paths.txt" "$root/paths.txt"
for seed in 301001 301002 301003; do
  python3 scripts/structure_pairs.py "$seed"
  python3 scripts/structure_growth.py "$seed"
  target/release/examples/structure_fit "$seed" > "$lab/retire-$seed.txt"
  cmp "$lab/retire-$seed.txt" "$root/retire-$seed.txt"
  python3 scripts/structure_capacity.py "$seed"
done
shasum -a 256 -c "$root/students.sha256"
# All sources of external evaluation are confined to this second phase.
python3 scripts/structure-solve.py
python3 neural/structure_exam.py panels
python3 neural/structure_exam.py matches
target/release/examples/structure_proof > "$lab/proofs.txt"
cmp "$lab/proofs.txt" "$root/proofs.txt"
python3 scripts/structure_diagnose.py
python3 scripts/structure_joint.py
python3 scripts/structure_global.py
python3 scripts/structure_witness.py
python3 scripts/structure_report.py
shasum -a 256 -c "$root/freeze.sha256"
