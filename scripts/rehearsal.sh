#!/bin/bash
# Train in dedicated experimental Knotrail repositories. A run never
# publishes to the pilot repositories. Requires retain-data first.
set -euo pipefail
cd "$(dirname "$0")/.."
work=${WORK:-work/rehearsal}
out=${OUT:-results/rehearsal}
mkdir -p "$work" "$out"
job=${1:-all}
case "$job" in
  train|test|all) ;;
  *) echo "Expected all, train or test" >&2; exit 1 ;;
esac
if [[ "$job" != test ]]; then
  for history in "$work"/*/history.knotrail; do
    if [[ -e "$history" ]]; then
      echo "Choose a fresh WORK directory for training. Found $history" >&2
      exit 1
    fi
  done
fi
cargo build --release --bin zero
if [[ "$job" != test ]]; then
  pids=()
  for seed in 1 2 3; do
    target/release/zero rehearse --seed "$seed" --threads 2 --work "$work" --out "$out" > "$work/seed-$seed.log" &
    pids+=("$!")
  done
  result=0
  for pid in "${pids[@]}"; do wait "$pid" || result=1; done
  if [[ $result == 1 ]]; then exit 1; fi
  for seed in 1 2 3; do
    target/release/zero rehearse --arm Cached --seed "$seed" --threads 4 --work "$work" --out "$out"
  done
fi
if [[ "$job" != train ]]; then
  target/release/zero rehearse-test --threads 8 --work "$work" --out "$out"
  python3 scripts/rehearsal-audit.py "$out"
fi
