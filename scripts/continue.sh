#!/bin/bash
# Reproduction excludes the reserved CONTINUE holdouts.
set -euo pipefail
cd "$(dirname "$0")/.."
work=${WORK:-work/continue-reproduction}
out=${OUT:-results/continue-reproduction}
if [[ -e "$work" || -e "$out" ]]; then
    echo "Choose unused WORK and OUT directories" >&2
    exit 1
fi
cargo build --release --bin zero
for stage in archive locate train curve; do
    target/release/zero select --stage "continue-$stage" --work "$work" --out "$out" --threads "${THREADS:-6}"
done
python3 scripts/continue-audit.py "$out"
