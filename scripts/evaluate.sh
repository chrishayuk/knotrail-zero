#!/bin/bash
# Everything that is measured on one trained Connect Four learner.
# usage: scripts/evaluate.sh DIR NAME [THREADS]
set -euo pipefail
cd "$(dirname "$0")/.."
dir=$1
name=$2
threads=${3:-6}
zero=./target/release/zero
game=connect-four
mkdir -p results
$zero show $dir/final.model > results/$name-model.txt
$zero arena --game $game --model $dir/final.model --pairs 50 --threads $threads > results/$name-arena.txt
$zero solved --game $game --model $dir/final.model --positions 400 --limit 20000000 --threads $threads > results/$name-solved.txt
$zero ladder --game $game --dir $dir --pairs 40 --sims 300 --threads $threads > results/$name-ladder.txt
$zero ablate --game $game --model $dir/final.model --data $dir/held-out.txt --pairs 40 --sims 300 --top 6 --threads $threads > results/$name-ablation.txt
$zero publish --game $game --dir $dir --games 20 > results/$name-knotrail.txt
cp $dir/log.txt results/$name-learning.txt
echo done $name
