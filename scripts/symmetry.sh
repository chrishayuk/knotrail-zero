#!/bin/bash
# Replay spent panels in separate directories.
set -euo pipefail
cd "$(dirname "$0")/.."
work=${WORK:-work/symmetry-reproduction}
out=${OUT:-results/symmetry-reproduction}
if [[ -e "$work" || -e "$out" ]]; then
    echo "Choose unused WORK and OUT paths" >&2
    exit 1
fi
mkdir -p "$work" "$out/rules"
(cd work/trust && shasum -a 256 -c ../../results/trust/scratch.sha256)
cargo build --release --locked --bin zero
stage() {
    local action=$1
    shift
    target/release/zero select --threads "${THREADS:-6}" --scratch "$work" --results "$out" \
        --stage "continue-adv-cap-acc-inter-trust-sym-$action" "$@"
}
stage prepare
(cd "$work" && shasum -a 256 mask spent) > "$out/scratch.sha256"
cmp results/symmetry/scratch.sha256 "$out/scratch.sha256"
stage exposure
stage train
stage diagnose
python3 scripts/symmetry-view.py "$out" "$work"
cmp results/symmetry/explorer.html "$out/explorer.html"
for file in results/symmetry/{exposure,map,discovery,fit-*,route-*,specialists-*,breaks-*}.txt results/symmetry/rules/*.txt; do
    cmp "$file" "$out/${file#results/symmetry/}"
done
if [[ ${1:-} == --diagnostics-only ]]; then exit 0; fi
cp results/symmetry/streams.txt "$out/"
stage seal
for file in results/symmetry/{exam-*,draws,clusters}.txt; do
    cmp "$file" "$out/${file##*/}"
done
for key in {240100..240102} {240104..240106}; do
    stage play --key "$key"
    diff <(cut -d ' ' -f1-6 "results/symmetry/play-$key.txt") <(cut -d ' ' -f1-6 "$out/play-$key.txt")
done
python3 scripts/symmetry-audit.py "$out" | tee "$out/summary.txt"
