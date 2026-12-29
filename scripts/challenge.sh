#!/bin/bash
# Re-run the neural comparison into a new folder. Never update Arena checkpoints here.
set -euo pipefail
cd "$(dirname "$0")/.."
export ZERO_LAB=${1:-work/new-challenge}
export ZERO_SCORES="$ZERO_LAB/results"
mkdir -p "$(dirname "$ZERO_LAB")"
mkdir "$ZERO_LAB" "$ZERO_SCORES"
cargo build --locked --release --example challenge
target/release/examples/challenge train "$ZERO_LAB/K" >"$ZERO_LAB/K.log"
for size in XS S M; do
    run="$size-budget"
    generations=8
    if [ "$size" = M ]; then run=M; fi
    if [ "$size" = XS ]; then generations=30; fi
    python3 neural/train.py "$size" "$ZERO_LAB/$run" --cpu 60 --generations "$generations" >"$ZERO_LAB/$run.log"
done
PYTHONPATH=neural python3 -c 'from compare import DEST,openings; (DEST/"openings.txt").write_text("zero_based_moves\n"+"\n".join(openings())+"\n")'
for name in K XS S M; do
    run="$name"
    if [ "$name" = XS ] || [ "$name" = S ]; then run="$name-budget"; fi
    cp "$ZERO_LAB/$run.log" "$ZERO_SCORES/$name-training.txt"
    python3 neural/compare.py "$name"
    python3 neural/control.py "$name"
    if [ "$name" != K ]; then python3 neural/clock.py "$name"; fi
    for g in 2 4 6 8; do python3 neural/curve.py "$name" "$g"; done
    python3 neural/ladder.py "$name"
done
python3 scripts/challenge-audit.py "$ZERO_SCORES"
python3 scripts/challenge-chart.py "$ZERO_SCORES"
