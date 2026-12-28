#!/bin/bash
# Reproduce the open work only. Requires the original local training archives.
set -euo pipefail
cd "$(dirname "$0")/.."
work=${WORK:-work/specialise-reproduction}
out=${OUT:-results/specialise-reproduction}
threads=${THREADS:-7}
if [[ -e "$work" || -e "$out" ]]; then
  echo "Choose fresh WORK and OUT directories" >&2
  exit 1
fi
cargo build --release --bin zero
for stage in oracle profile train matches proof; do
  target/release/zero specialise --stage "$stage" --out "$out" --work "$work" --threads "$threads"
done
python3 scripts/specialise-audit.py "$out"
