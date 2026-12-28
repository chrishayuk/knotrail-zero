#!/bin/bash
# Repeat the autonomous stages with the older local work archives.
# Draw independent examination streams only if explicitly requested.
set -euo pipefail
cd "$(dirname "$0")/.."
out=${OUT:-results/achievable-reproduction}
work=${WORK:-work/achievable-reproduction}
if [[ -e "$out" || -e "$work" ]]; then
    echo "Choose unused WORK and OUT directories" >&2
    exit 1
fi
mkdir -p "$out" "$work"
cp results/achievable/protocol.md "$out/"
cargo build --release --locked --bin zero
stage() {
    local action=$1
    shift
    target/release/zero select --stage "continue-adv-cap-$action" --scratch "$work" --results "$out" --threads "${THREADS:-6}" "$@"
}
for name in prepare fit sixth allocate; do
    stage "$name"
done
for key in {232201..232205}; do
    stage matches --key "$key"
done
if [[ ${1:-} == "--fresh" ]]; then
    python3 scripts/achievable-freeze.py "$out" "$work"
    stage sealed
    python3 scripts/achievable-audit.py "$out"
fi
