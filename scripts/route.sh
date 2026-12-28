#!/bin/bash
# Reconstruct the open comparisons using the existing STRATEGY archives.
# The single sealed assessment has already been recorded. Never rerun it here.
set -euo pipefail
cd "$(dirname "$0")/.."
out=${OUT:-results/route-reproduction}
threads=${THREADS:-8}
if [[ -e "$out" ]]; then
    echo "Choose a fresh OUT directory" >&2
    exit 1
fi
cargo build --release --bin zero
for stage in term fit matches open; do
    target/release/zero route --stage "$stage" --out "$out" --threads "$threads"
done
python3 scripts/route-audit.py "$out"
if [[ ! -f results/capability/capabilities.sqlite ]]; then
    python3 scripts/capability-graph.py
fi
python3 scripts/capability-case.py results/capability "$out"
