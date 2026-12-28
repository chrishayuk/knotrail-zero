#!/bin/bash
# Measure the stored pilots without search and try one extra layer at 10 and 15.
# Train missing pilots first with scripts/experiment.sh --train-only ARM SEED 15 600.
set -euo pipefail
cd "$(dirname "$0")/.."
threads=${1:-8}
zero=$PWD/target/release/zero
out=$PWD/results/depth
mkdir -p "$out"
cd work/experiments
files=()
for arm in baseline starts; do
  for seed in 1 2 3; do
    file=$arm-$seed-15-600/learning.knotrail
    test -f "$file" || { echo "missing $file" >&2; exit 1; }
    files+=("$file")
  done
done
list=$(IFS=,; echo "${files[*]}")
"$zero" direct --files "$list" --threads "$threads" > direct.txt
cp direct.txt "$out/"
for seed in 1 2 3; do
  "$zero" depth --file "starts-$seed-15-600/learning.knotrail" \
    --game connect-four --policy --starts mixed --seed "$seed" --games 600 --sims 300 \
    --generations 10,15 --links 32 --threads "$threads" --save "$out" > "depth-$seed.txt"
  cp "depth-$seed.txt" "$out/"
done
