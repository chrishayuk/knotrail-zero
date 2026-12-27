#!/bin/bash
# ZERO-014: every measurement of why a finished loop stopped getting better.
# usage: scripts/diagnose.sh SEED FILE [THREADS]
# FILE is the repository of a Connect Four loop with the settings of
# scripts/full-loop.sh. It is only read. A result that is there already is
# kept, so the script goes on after a stop. Hours, not minutes.
set -euo pipefail
cd "$(dirname "$0")/.."
seed=$1
file=$2
threads=${3:-8}
zero=${ZERO:-./target/release/zero}
out=results/regression
mkdir -p $out
others=$(for k in 1 2 3; do
  if [ "$k" != "$seed" ]; then echo "arena/Players/seed-$k-guided.model"; fi
done | paste -sd, -)
measure() {
  name=$1
  shift
  to=$out/$name-seed-$seed.txt
  if [ -f "$to" ]; then
    echo "$to is there"
    return
  fi
  $zero "$@" --file "$file" --threads "$threads" > "$to.part"
  mv "$to.part" "$to"
  echo "$to"
}
measure rejudged rejudge --pairs 2000
measure frozen-policy frozen-policy --pairs 1000
measure replay replay --policy --game connect-four --seed "$seed" --games 2000 --sims 300
measure tactics tactics --each 300 --limit 1000000
measure curves curves --policy --game connect-four --seed "$seed" --games 2000 --sims 300
measure joint joint --pairs 2000
measure matrix round-robin --pairs 1000
measure matrix-equal-time round-robin --pairs 1000 --equal-time
measure fixed against-fixed --pairs 1000 --others "$others"
measure exam exam --positions 3000
measure experience experience --policy --game connect-four --seed "$seed" --games 2000 --sims 300
