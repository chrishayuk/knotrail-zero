#!/bin/bash
# Requires the three archived pilots plus the retention, future and strategy root ledgers.
set -euo pipefail
cd "$(dirname "$0")/.."
work=${WORK:-work/consolidate}
out=${OUT:-results/consolidate}
threads=${THREADS:-8}
if [[ -e "$work" || -e "$out/screen.txt" || -e "$out/C2-1-100.txt" ]]; then
  echo "Use fresh WORK and OUT directories for a new study" >&2
  exit 1
fi
cargo build --release --bin zero
study() {
  target/release/zero consolidate --work "$work" --out "$out" --threads "$threads" "$@"
}
study
study --screen
study --end 500 --arms "$(cat "$out/extend.txt")"
study --matches
study --guided
study --proofs
study --repeat
study --repair
study --transfer
python3 scripts/consolidate-audit.py "$out"
python3 scripts/consolidate-case.py "$out" "$work"
