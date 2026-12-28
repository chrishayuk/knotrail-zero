#!/bin/bash
# A smaller, longitudinal mixed-start run. The ordinary loop already replays
# three generations. Keep six here and log the storage cost of every revision.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p work/retention
run_seed() {
  local seed=$1 folder=work/retention/long-$1
  if [[ $window == 3 ]]; then folder=work/retention/control-$1; fi
  mkdir -p "$folder"
  target/release/zero learn --policy --game connect-four --starts mixed --seed "$seed" \
    --games 100 --sims 100 --pairs 25 --rounds 1 --policy-rounds 1 --window "$window" \
    --threads "${THREADS:-3}" --out "$folder" --generations 100 >> "$folder/learn.log"
}
window=${1:-6}
[[ $window == 3 || $window == 6 ]] || exit 2
pids=()
for seed in 101 102 103; do
  run_seed "$seed" &
  pids+=("$!")
done
status=0
for pid in "${pids[@]}"; do
  wait "$pid" || status=1
done
exit "$status"
