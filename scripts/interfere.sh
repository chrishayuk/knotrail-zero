#!/bin/bash
# Replay the registered comparisons in separate directories.
set -euo pipefail
cd "$(dirname "$0")/.."
work=${WORK:-work/interfere-reproduction}
out=${OUT:-results/interfere-reproduction}
if [[ -e "$work" || -e "$out" ]]; then
    echo "Choose unused WORK and OUT paths" >&2
    exit 1
fi
mkdir -p "$work" "$out"
cp results/interfere/protocol.md "$out/"
cargo build --release --locked --bin zero
stage() {
    local action=$1
    shift
    target/release/zero select --threads "${THREADS:-6}" --scratch "$work" --results "$out" \
        --stage "continue-adv-cap-acc-inter-$action" "$@"
}
stage map
python3 scripts/interfere-map.py "$out" "$work"
stage oracle
stage context
stage lock
stage sample
for file in results/interfere/{map-*,oracle-*,fixed-*,fit-*,lock-*,labels-*,sample-*,trace-summary}.txt results/interfere/scratch.sha256; do
    cmp "$file" "$out/${file##*/}"
done
for file in results/interfere/rules/*.txt; do cmp "$file" "$out/rules/${file##*/}"; done
if [[ ${1:-} == --fit-only ]]; then exit 0; fi
stage prepare
(cd "$work" && shasum -a 256 mask) > "$out/mask.sha256"
cmp results/interfere/mask.sha256 "$out/mask.sha256"
if [[ ${1:-} == --fresh ]]; then
    python3 scripts/interfere-freeze.py "$out" "$work"
else
    cp results/interfere/streams.txt "$out/"
fi
stage seal
if [[ ${1:-} != --fresh ]]; then
    for file in results/interfere/{clusters,draws,audit-*}.txt; do
        cmp "$file" "$out/${file##*/}"
    done
fi
for key in {238100..238102}; do stage play --key "$key"; done
python3 scripts/interfere-audit.py "$out" | tee "$out/summary.txt"
python3 scripts/interfere-view.py "$out"
