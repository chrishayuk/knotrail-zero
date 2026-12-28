#!/bin/bash
# Deterministic replay of spent panels. Never draw a new qualification key here.
set -euo pipefail
cd "$(dirname "$0")/.."
work=${WORK:-work/context-access-reproduction}
out=${OUT:-results/context-access-reproduction}
if [[ -e "$work" || -e "$out" ]]; then
    echo "Supply unused WORK and OUT paths" >&2
    exit 1
fi
ref=results/context-access
mkdir -p "$work" "$out/rules"
(cd work/equivalence && shasum -a 256 -c ../../results/equivalence/scratch.sha256)
cargo build --release --locked --bin zero
stage() {
    target/release/zero select --threads "${THREADS:-6}" --scratch "$work" --results "$out" \
        --stage "continue-adv-cap-acc-inter-trust-sym-eq-ctx-$1"
}
stage prepare
stage train
stage diagnose
stage route
stage exclude
manifest="$PWD/$ref/scratch.sha256"
(cd "$work" && shasum -a 256 -c "$manifest")
for file in "$ref"/{source-*,routing-*}.txt "$ref"/rules/*.txt; do
    cmp "$file" "$out/${file#"$ref"/}"
done
for file in "$ref"/access-*.txt; do
    diff <(cut -d ' ' -f1-4,7- "$file") <(cut -d ' ' -f1-4,7- "$out/${file##*/}")
done
if [[ ${1:-} == --training-only ]]; then exit 0; fi
stage progress
cp "$ref/streams.txt" "$out/"
stage exam
for file in "$ref"/{progress-*,draws,exam-*}.txt; do
    cmp "$file" "$out/${file##*/}"
done
stage play
diff <(cut -d ' ' -f1-7 "$ref/play.txt") <(cut -d ' ' -f1-7 "$out/play.txt")
python3 scripts/context-access-audit.py "$out" | tee "$out/summary.txt"
