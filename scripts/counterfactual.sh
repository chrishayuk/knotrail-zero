#!/bin/bash
# ZERO-014: how the loop goes on if the verdict on one candidate is reversed,
# beside how it goes on as it was. Both with the same new random numbers, for several
# seeds, since any change at all sends the loop another way: the spread of the
# histories without the reversal says how much of a difference is chance.
# usage: scripts/counterfactual.sh SEED FILE GENERATION PART [GENERATIONS_MORE [THREADS]]
# FILE must be a copy: every history becomes a branch in it. PART is 0 for the
# evaluation and 1 for the policy. Histories that are finished are not run again.
set -euo pipefail
cd "$(dirname "$0")/.."
seed=$1
file=$2
generation=$3
part=$4
more=${5:-8}
threads=${6:-8}
zero=${ZERO:-./target/release/zero}
if [ ! -w "$file" ]; then
  echo "$file cannot be written: give a copy" >&2
  exit 1
fi
until=$((generation + more))
for reseed in 101 102 103; do
  for decision in kept reversed; do
    line=$decision-$generation-$part-$reseed
    options=(--file "$file" --line "$line" --policy --game connect-four --seed "$seed"
      --games 2000 --sims 300 --threads "$threads" --reseed-from "$generation" --reseed "$reseed")
    reverse=()
    if [ $decision = reversed ]; then reverse=(--reverse); fi
    # A line that has begun is refused here, and goes on below.
    $zero fork "${options[@]}" --generation "$generation" --part "$part" ${reverse[@]+"${reverse[@]}"} 2>/dev/null || true
    $zero learn "${options[@]}" --generations $until | grep "opened in\|^done"
  done
done
