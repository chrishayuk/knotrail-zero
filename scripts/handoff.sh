#!/bin/bash
# Recheck how often the frozen sixth-column gate can safely intervene.
set -euo pipefail
cd "$(dirname "$0")/.."
out=${OUT:-results/handoff-reproduction}
work=${WORK:-work/handoff-reproduction}
if [[ -e "$out" || -e "$work" ]]; then
    echo "Choose unused WORK and OUT directories" >&2
    exit 1
fi
mkdir -p "$out" "$work"
cp results/handoff/protocol.md "$out/"
cargo build --release --locked --bin zero
stage() {
    local action=$1
    shift
    target/release/zero select --stage "continue-adv-cap-handoff-$action" --scratch "$work" --results "$out" --threads "${THREADS:-6}" "$@"
}
stage past
stage fit
for key in {234010..234014}; do
    stage play --key "$key"
done
if [[ ${1:-} == "--fresh" ]]; then
    python3 scripts/handoff-freeze.py "$out" "$work"
    stage sealed
    python3 scripts/handoff-audit.py "$out"
fi
