#!/bin/bash
# Use fresh output directories and replay the same spent keys, never fit on them.
set -euo pipefail
cd "$(dirname "$0")/.."
work=${WORK:-work/trust-reproduction}
out=${OUT:-results/trust-reproduction}
if [[ -e "$work" || -e "$out" ]]; then
    echo "Choose unused WORK and OUT paths" >&2
    exit 1
fi
mkdir -p "$work" "$out/rules"
cargo build --release --locked --bin zero
stage() {
    local action=$1
    shift
    target/release/zero select --threads "${THREADS:-6}" --scratch "$work" --results "$out" \
        --stage "continue-adv-cap-acc-inter-trust-$action" "$@"
}
stage prepare
(cd "$work" && shasum -a 256 mask wave-0 wave-1) > "$out/scratch.sha256"
cmp results/trust/scratch.sha256 "$out/scratch.sha256"
cmp results/trust/populations.txt "$out/populations.txt"
stage support
for file in results/trust/{scores,support}-*.txt results/trust/rules/*.txt; do
    cmp "$file" "$out/${file#results/trust/}"
done
stage probe
cmp results/trust/probe.txt "$out/probe.txt"
if [[ ${1:-} == --fit-only ]]; then exit 0; fi
cp results/trust/streams.txt "$out/"
stage seal
for file in results/trust/{clusters,draws,audit-*,mirror-*,attribution-*}.txt; do
    cmp "$file" "$out/${file##*/}"
done
for key in {239100..239102}; do
    stage play --key "$key"
    diff <(cut -d ' ' -f1-6 "results/trust/play-$key.txt") <(cut -d ' ' -f1-6 "$out/play-$key.txt")
done
python3 scripts/trust-audit.py "$out" | tee "$out/summary.txt"
