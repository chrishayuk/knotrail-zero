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
# Another engine must not change the lock file of the released one, and two
# runs at once would put back each other's.
if ! mkdir target/perf-running; then
  echo "another run is under way, or remove target/perf-running" >&2
  exit 1
fi
lock=$(mktemp)
cp Cargo.lock "$lock"
trap 'cp "$lock" Cargo.lock; rm -f "$lock"; rmdir target/perf-running' EXIT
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
  $perf storage 10000 3
  $perf sparse 10000 3
  for seed in 1 2 3; do
    echo "## ZERO-PERF-004, seed $seed"
    $perf views bench/c4-seed-$seed.model 10
  done
  for seed in 1 2 3; do
    echo "## ZERO-PERF-005, seed $seed"
    $perf replay bench/c4-seed-$seed.model 10
  done
  uptime
} > "$out"
echo "wrote $out"
