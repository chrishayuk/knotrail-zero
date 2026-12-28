#!/bin/bash
# Uses the local archives of the REPAIR and consolidation campaigns.
set -euo pipefail
cd "$(dirname "$0")/.."
work=${WORK:-work/capability-reproduction}
out=${OUT:-results/capability-reproduction}
threads=${THREADS:-8}
if [[ -e "$work" || -e "$out" ]]; then
  echo "Choose fresh WORK and OUT directories" >&2
  exit 1
fi
cargo build --release --bin zero
for stage in record fit gate proofs matches more repeat graph package; do
  target/release/zero capability --stage "$stage" --work "$work" --out "$out" --threads "$threads"
done
python3 scripts/capability-graph.py "$out"
python3 scripts/capability-audit.py "$out"
python3 scripts/capability-case.py "$out"
