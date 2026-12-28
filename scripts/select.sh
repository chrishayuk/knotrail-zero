#!/bin/bash
# Replay the historical controls without drawing another holdout.
set -euo pipefail
cd "$(dirname "$0")/.."
work=${WORK:-work/select-reproduction}
out=${OUT:-results/select-reproduction}
threads=${THREADS:-6}
if [[ -e "$work" || -e "$out" ]]; then
    echo "Use fresh WORK and OUT directories" >&2
    exit 1
fi
cargo build --release --bin zero
for stage in swap train matches qualify; do
    target/release/zero select --stage "$stage" --work "$work" --out "$out" --threads "$threads"
done
python3 scripts/select-audit.py "$out"
