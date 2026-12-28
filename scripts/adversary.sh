#!/bin/bash
# Reproduce without reusing either fresh ADVERSARY population.
set -euo pipefail
cd "$(dirname "$0")/.."
out=${OUT:-results/adversary-reproduction}
work=${WORK:-work/adversary-reproduction}
if [[ -e "$out" || -e "$work" ]]; then
    echo "Choose unused WORK and OUT directories" >&2
    exit 1
fi
cargo build --release --bin zero
for stage in diagnose detail train pilot; do
    target/release/zero select --stage "continue-adv-$stage" --scratch "$work" --results "$out" --threads "${THREADS:-6}"
done
python3 scripts/adversary-audit.py "$out"
