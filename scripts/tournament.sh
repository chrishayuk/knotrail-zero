#!/bin/bash
# Replay in a fresh directory. No learning archives or network required after building.
set -euo pipefail
cd "$(dirname "$0")/.."
dir=${1:-work/arena-cup}
threads=${2:-8}
mkdir -p "$(dirname "$dir")"
mkdir "$dir" "$dir/scratch" "$dir/results"
cp -R results/tournament/players "$dir/results/"
cargo build --locked --release --bin zero
for stage in screen ladder solve league rivals confirm remaining; do
    echo "Running $stage"
    target/release/zero select --threads "$threads" --scratch "$dir/scratch" \
        --results "$dir/results" --stage "continue-adv-cap-acc-inter-trust-sym-eq-cup-$stage"
done
python3 scripts/tournament-audit.py "$dir/results" --write "$dir/tournament.json"
for f in accuracy endgames openings; do
    cmp "results/tournament/$f.txt" "$dir/results/$f.txt"
done
fixed() {
    awk 'NR>1 && $3!="clock" && $3!="calibrated" {print $1,$2,$3,$4,$5,$6,$7,$8,$11}' "$1" | sort
}
for f in screen ladder perfect league rivals confirm remaining; do
    diff -u <(fixed "results/tournament/$f.txt") <(fixed "$dir/results/$f.txt")
done
echo "Fixed-work results reproduced. Timings and clock-based games vary."
