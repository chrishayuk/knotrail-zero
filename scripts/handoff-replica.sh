#!/bin/bash
# Refit the experimental column and gate twice. All recorded runs are read-only.
set -euo pipefail
cd "$(dirname "$0")/.."
out=${OUT:-results/handoff-replica-reproduction}
work=${WORK:-work/handoff-replica-reproduction}
if [[ -e "$out" || -e "$work" ]]; then
    echo "Choose unused WORK and OUT directories" >&2
    exit 1
fi
mkdir -p "$out" "$work"
cp results/handoff-replica/protocol.md "$out/"
cargo build --release --locked --bin zero
stage() {
    local action=$1
    shift
    target/release/zero select --stage "continue-adv-cap-replica-$action" --scratch "$work" --results "$out" --threads "${THREADS:-6}" "$@"
}
stage past
stage fit
if [[ ${1:-} == "--fresh" ]]; then
    python3 scripts/handoff-replica-freeze.py "$out" "$work"
    stage sealed
fi
for key in {235010..235019}; do
    stage play --key "$key"
done
if [[ ${1:-} == "--fresh" ]]; then
    python3 scripts/handoff-replica-audit.py "$out"
fi
