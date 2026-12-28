#!/bin/bash
# The sixth-column follow-up needs the CAPABILITY exclusion files.
set -euo pipefail
cd "$(dirname "$0")/.."
out=${OUT:-results/realise-reproduction}
work=${WORK:-work/realise-reproduction}
if [[ -e "$out" || -e "$work" ]]; then
    echo "Choose unused WORK and OUT directories" >&2
    exit 1
fi
mkdir -p "$out" "$work"
cp results/realise/protocol.md "$out/"
cargo build --release --locked --bin zero
stage() {
    local action=$1
    shift
    target/release/zero select --stage "continue-adv-cap-$action" --scratch "$work" --results "$out" --threads "${THREADS:-6}" "$@"
}
stage past
stage extension-fit
for key in {233010..233014}; do
    stage extension-play --key "$key"
done
if [[ ${1:-} == "--fresh" ]]; then
    python3 scripts/realise-freeze.py "$out" "$work"
    stage extension-sealed
    python3 scripts/realise-audit.py "$out"
fi
