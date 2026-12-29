#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
dir=${1:-work/championship-replay}
mkdir -p "$(dirname "$dir")"
mkdir "$dir" "$dir/scratch" "$dir/results"
cargo build --locked --release --bin zero
for part in export scaling ten replicas clock misses; do
    target/release/zero select --threads "${2:-8}" --scratch "$dir/scratch" --results "$dir/results" \
        --stage "continue-adv-cap-acc-inter-trust-sym-eq-cup-champ-$part"
done
python3 scripts/championship.py "$dir/results"
for f in openings.txt misses.txt options.txt accuracy.txt direct.model guided.model champion.model; do
    cmp "results/championship/$f" "$dir/results/$f"
done
for f in scaling ten replicas; do
    diff -u <(cut -d' ' -f1-8,11 "results/championship/$f.txt") <(cut -d' ' -f1-8,11 "$dir/results/$f.txt")
done
