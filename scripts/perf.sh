#!/bin/bash
# ZERO-PERF: three benchmarks for the engine, on the released Knotrail or on
# any other checkout of it.
# usage: scripts/perf.sh NAME [PATH_OF_A_KNOTRAIL_CHECKOUT]
# Writes results/perf-NAME.txt. Every value is compared with the compiled
# evaluator bit for bit, and a difference ends the run with an error.
set -euo pipefail
cd "$(dirname "$0")/.."
name=$1
engine=${2:-}
out=results/perf-$name.txt
target=target/perf-$name
options=()
if [ -n "$engine" ]; then
  options=(--config "patch.\"https://github.com/chrishayuk/knotrail\".knotrail.path=\"$engine\"")
fi
# Another engine must not change the lock file of the released one.
lock=$(mktemp)
cp Cargo.lock "$lock"
trap 'cp "$lock" Cargo.lock; rm -f "$lock"' EXIT
cargo build --release --bin perf --target-dir "$target" ${options[@]+"${options[@]}"}
perf=$target/release/perf
{
  if [ -n "$engine" ]; then
    echo "engine: $(git -C "$engine" rev-parse HEAD), files changed since: $(git -C "$engine" status --porcelain | wc -l | tr -d ' ')"
  else
    echo "engine: the release named in Cargo.toml"
  fi
  uptime
  for seed in 1 2 3; do
    echo "## ZERO-PERF-001, seed $seed"
    $perf observe bench/c4-seed-$seed.model 10
  done
  echo "## ZERO-PERF-002, seed 1"
  $perf probe bench/c4-seed-1.model 3
  echo "## ZERO-PERF-003"
  $perf checkpoint 10000 3
  uptime
} > "$out"
echo "wrote $out"
