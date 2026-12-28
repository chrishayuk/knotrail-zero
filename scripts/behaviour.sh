#!/bin/bash
# Reuse the registered draws unless explicitly asked for a separate pilot.
set -euo pipefail
cd "$(dirname "$0")/.."
work=${WORK:-work/behaviour-reproduction}
out=${OUT:-results/behaviour-reproduction}
if [[ -e "$work" || -e "$out" ]]; then
    echo "Choose unused WORK and OUT paths" >&2
    exit 1
fi
mkdir -p "$work" "$out"
cp results/behaviour/protocol.md "$out/"
cargo build --release --locked --bin zero
stage() {
    local action=$1
    shift
    target/release/zero select --threads "${THREADS:-6}" --scratch "$work" --results "$out" \
        --stage "continue-adv-cap-acc-$action" "$@"
}
stage catalogue
stage organise
for file in results/behaviour/{tables,trials,sources,patches}-*.txt; do
    cmp "$file" "$out/${file##*/}"
done
if [[ ${1:-} == --fit-only ]]; then exit 0; fi
if [[ ${1:-} == --fresh ]]; then
    python3 scripts/behaviour-freeze.py "$out"
else
    cp results/behaviour/streams.txt "$out/"
fi
stage qualify
if [[ ${1:-} != --fresh ]]; then
    for file in results/behaviour/{clusters,draws,audit-*}.txt; do
        cmp "$file" "$out/${file##*/}"
    done
fi
for key in {237100..237102}; do stage compare --key "$key"; done
python3 scripts/behaviour-audit.py "$out" | tee "$out/summary.txt"
