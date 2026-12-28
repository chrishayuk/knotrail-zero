#!/bin/bash
# Only --fresh draws new boards. Without it, replay the registered comparison.
set -euo pipefail
cd "$(dirname "$0")/.."
work=${WORK:-work/accumulate-reproduction}
out=${OUT:-results/accumulate-reproduction}
if [[ -e "$work" || -e "$out" ]]; then
    echo "Choose two unused directories" >&2
    exit 1
fi
mkdir -p "$work" "$out"
cp results/accumulate/protocol.md "$out/"
cargo build --release --locked --bin zero
stage() {
    local name=$1
    shift
    target/release/zero select --threads "${THREADS:-6}" --scratch "$work" --results "$out" \
        --stage "continue-adv-cap-acc-$name" "$@"
}
stage fit
stage replay
if [[ ${1:-} == --fresh ]]; then
    python3 scripts/accumulate-freeze.py "$out" "$work"
else
    cp results/accumulate/streams.txt "$out/"
    for name in results/accumulate/plan-*.txt; do cmp "$name" "$out/${name##*/}"; done
    cmp results/accumulate/replay-draws.txt "$out/replay-draws.txt"
fi
stage sealed
stage export
for file in results/accumulate/players/*.zero; do cmp "$file" "$out/players/${file##*/}"; done
for key in {236200..236204}; do stage play --key "$key"; done
python3 scripts/accumulate-audit.py "$out" | tee "$out/summary.txt"
