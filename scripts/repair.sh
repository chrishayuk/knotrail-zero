#!/bin/bash
# Requires local archives from retention, future, strategy and consolidation.
set -euo pipefail
cd "$(dirname "$0")/.."
work=${WORK:-work/repair}
out=${OUT:-results/repair}
threads=${THREADS:-8}
if [[ -e "$work" || -e "$out/R-101-500.txt" ]]; then
  echo "Run with fresh WORK and OUT directories" >&2
  exit 1
fi
cargo build --release --bin zero
for stage in wake single branches long diagnostic proofs matches extend; do
  target/release/zero repair --stage "$stage" --work "$work" --out "$out" --threads "$threads"
done
python3 scripts/repair-audit.py "$out"
python3 scripts/repair-case.py "$out" "$work"
