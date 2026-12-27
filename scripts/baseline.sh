#!/bin/bash
# ZERO-PERF-006: what our own evaluator costs on the recorded positions. No
# engine takes part.
# usage: scripts/baseline.sh > results/perf-baseline.txt
set -euo pipefail
cd "$(dirname "$0")/.."
cargo build --release --bin perf
perf=./target/release/perf
uptime
for count in 224 2240; do
  for seed in 1 2 3; do
    $perf trials bench/positions-$count.txt bench/c4-seed-$seed.model
  done
done | awk 'NR < 3 || !/^\|(---| positions from)/'
uptime
