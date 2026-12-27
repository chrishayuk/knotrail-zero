#!/bin/bash
# Everything that is measured on one trained Connect Four learner.
# usage: scripts/evaluate.sh DIR NAME [THREADS [OPTIONS OF LEARN]]
# DIR holds learning.knotrail. The options are those the learner was made with,
# without --out and --generations.
set -euo pipefail
cd "$(dirname "$0")/.."
dir=$1
name=$2
threads=${3:-6}
shift $(($# < 3 ? $# : 3))
zero=./target/release/zero
game=connect-four
text=$dir/text
mkdir -p results
$zero export --game $game --out $dir --to $text --threads $threads "$@"
$zero show $text/final.model > results/$name-model.txt
$zero arena --game $game --model $text/final.model --pairs 50 --threads $threads > results/$name-arena.txt
$zero solved --game $game --model $text/final.model --positions 400 --limit 20000000 --threads $threads > results/$name-solved.txt
$zero ladder --game $game --dir $text --pairs 40 --sims 300 --threads $threads > results/$name-ladder.txt
$zero ablate --game $game --model $text/final.model --data $text/held-out.txt --pairs 40 --sims 300 --top 6 --threads $threads > results/$name-ablation.txt
$zero examine --file $dir/learning.knotrail --games 20 > results/$name-knotrail.txt
echo done $name
