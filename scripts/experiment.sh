#!/bin/bash
# One way of learning against the others: train, then measure what every
# generation can do. All arms have the same games, simulations and seeds, and
# differ in one thing.
# usage: scripts/experiment.sh [--train-only] ARM SEED [GENERATIONS [GAMES [THREADS]]]
# With --train-only, leave measurement to zero compare across several runs.
# Results are chosen between by the open set of tactics. The sealed one is not
# touched here.
set -euo pipefail
cd "$(dirname "$0")/.."
train_only=false
if [[ ${1:-} == --train-only ]]; then
  train_only=true
  shift
fi
arm=$1
seed=$2
generations=${3:-30}
games=${4:-2000}
threads=${5:-8}
zero=${ZERO:-./target/release/zero}
case $arm in
  baseline) way=() ;;
  adaptive) way=(--adaptive) ;;
  ungated) way=(--ungated) ;;
  starts) way=(--starts mixed) ;;
  noise) way=(--noise 0.25) ;;
  past) way=(--past 0.25) ;;
  window) way=(--window 10) ;;
  ungated-starts) way=(--ungated --starts mixed) ;;
  *)
    echo "arms: baseline adaptive ungated starts noise past window ungated-starts" >&2
    exit 1
    ;;
esac
name=$arm-$seed-$generations-$games
folder=work/experiments/$name
out=results/experiments
mkdir -p "$folder" $out
options=(--policy --game connect-four --seed "$seed" --games "$games" --sims 300
  --threads "$threads" --out "$folder" ${way[@]+"${way[@]}"})
$zero learn "${options[@]}" --generations "$generations" >> "$folder/learn.log"
if ! $train_only; then
  $zero tactics --file "$folder/learning.knotrail" --each 300 --limit 1000000 --threads "$threads" > "$out/$name-tactics.txt.part"
  mv "$out/$name-tactics.txt.part" "$out/$name-tactics.txt"
  $zero curves "${options[@]}" --match-pairs 500 > "$out/$name-curves.txt.part"
  mv "$out/$name-curves.txt.part" "$out/$name-curves.txt"
fi
echo "$name"
