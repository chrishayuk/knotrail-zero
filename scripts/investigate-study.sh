#!/bin/bash
# Run from a clean checkout with the reference Direct assessment assets installed.
set -euo pipefail
cd "$(dirname "$0")/.."
root=results/investigate
lab=work/investigate
mkdir -p "$lab" work/zero-iii
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1
cargo build --locked --offline --release --example direct_games --example challenge \
   --example investigate_search --example investigate_fit --example investigate_order --example investigate_proof
for seed in 301001 301002 301003; do
    if ! test -f "work/zero-iii/path-$seed.txt"; then
        target/release/examples/direct_games "$seed" >"work/zero-iii/path-$seed.txt"
    fi
done
grep '/path-' results/zero-iii/rebuild.sha256 | shasum -a 256 -c -
python3 scripts/investigate_starts.py
for seed in 301001 301002 301003 0; do
    target/release/examples/investigate_search "$seed" > "$lab/bank-$seed.txt"
done
for seed in 301001 301002 301003; do
    python3 scripts/investigate.py "$seed" > "$lab/cost-$seed.log"
    target/release/examples/investigate_fit "$seed" > "$lab/fit-$seed.log"
done
python3 scripts/investigate_freeze.py
shasum -a 256 -c "$root/students.sha256"
python3 scripts/investigate_ledger.py
# The external assessment begins after the model and evidence hashes match.
python3 neural/investigate_exam.py
target/release/examples/investigate_proof > "$lab/proofs.txt"
cmp "$lab/proofs.txt" "$root/proofs.txt"
target/release/examples/investigate_order > "$lab/order.txt"
python3 scripts/investigate_report.py
python3 scripts/investigate_evidence.py
python3 scripts/investigate_plot.py
shasum -a 256 -c "$root/freeze.sha256"
