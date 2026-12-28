#!/bin/bash
# Rebuild the four exploratory stages. Sealed evaluation is a separate one-use run.
set -euo pipefail
cd "$(dirname "$0")/.."
work=${WORK:-work/generalise-reproduction}
out=${OUT:-results/generalise-reproduction}
if [[ -e "$work" || -e "$out" ]]; then
    echo "Use unused WORK and OUT directories" >&2
    exit 1
fi
cargo build --release --bin zero
for step in train fit games panels; do
    target/release/zero select --stage "general-$step" --threads "${THREADS:-8}" --work "$work" --out "$out"
done
python3 scripts/generalise-audit.py "$out"
