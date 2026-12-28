#!/bin/bash
# Repeat the study. Needs the local work archives of the earlier studies.
set -euo pipefail
cd "$(dirname "$0")/.."
work=${WORK:-work/early-exit-reproduction}
out=${OUT:-results/early-exit-reproduction}
if [[ -e "$work" || -e "$out" ]]; then
    echo "Choose unused WORK and OUT directories" >&2
    exit 1
fi
cargo build --release --bin zero
for stage in calibrate bench profile holdout games panels; do
    target/release/zero select --stage "early-$stage" --work "$work" --out "$out" --threads "${THREADS:-6}"
done
python3 scripts/early-exit-audit.py "$out"
