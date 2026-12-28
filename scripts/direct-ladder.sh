#!/bin/bash
# Run from the three completed mixed-start pilots. The checkpoint from
# generation 5 was selected for its earlier 30-simulation match score.
set -euo pipefail
cd "$(dirname "$0")/.."
out=$PWD/results/composition
mkdir -p "$out"
cd work/experiments
threads=${1:-8}
ladder() {
  local g=$1
  shift
  local files=starts-3-15-600/learning.knotrail
  if [[ $g == 15 ]]; then
    files=starts-1-15-600/learning.knotrail,starts-2-15-600/learning.knotrail,$files
  fi
  ../../target/release/zero direct-ladder --generation "$g" --files "$files" --threads "$threads" "$@"
}
if [[ ${2:-} != --repeat-only ]]; then
  ladder 15 > final-ladder.txt
  ladder 5 > peak-ladder.txt
  for g in 5 15; do
    ladder "$g" --match-pairs 2401 > "all-openings-$g.txt"
  done
  cp final-ladder.txt peak-ladder.txt all-openings-5.txt all-openings-15.txt "$out/"
fi
{
  for seed in 81001 81002 81003 81004 81005; do
    echo "# match seed $seed"
    for g in 15 5; do
      ladder "$g" --match-pairs 2401 --match-seed "$seed" --budgets 100
    done
  done
} > repeats-100.txt
cp repeats-100.txt "$out/"
