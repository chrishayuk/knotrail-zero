#!/bin/bash
# Replay the matched scheduling experiment with the frozen predictors.
set -euo pipefail
cd "$(dirname "$0")/.."
out=${OUT:-results/rollout-budget-reproduction}
scratch=${WORK:-work/achievable/schedule-reproduction}
mkdir -p "$scratch" "$out"
ln -s "$PWD/results/achievable/rules" "$scratch/rules"
cargo build --locked --release --bin zero
for key in {232301..232310}; do
  test ! -e "$out/budget-$key.txt" && test ! -e "$out/slots-$key.txt" || exit 1
  target/release/zero select --threads "${THREADS:-6}" --stage continue-adv-cap-budget --key "$key" --results "$scratch"
  mv "$scratch/budget-$key.txt" "$scratch/slots-$key.txt" "$out/"
  echo "completed $key"
done
