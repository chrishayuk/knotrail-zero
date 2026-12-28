#!/bin/bash
# Replay the completed SYMMETRY extension into unused directories.
set -euo pipefail
cd "$(dirname "$0")/.."
work=${WORK:-work/equivalence-reproduction}
out=${OUT:-results/equivalence-reproduction}
if [[ -e "$work" || -e "$out" ]]; then
    echo "Choose unused WORK and OUT paths" >&2
    exit 1
fi
ref=results/equivalence
mkdir -p "$work" "$out/rules"
(cd work/symmetry && shasum -a 256 -c ../../results/symmetry/scratch.sha256)
cargo build --release --locked --bin zero
stage() {
    local action=$1
    shift
    target/release/zero select --threads "${THREADS:-6}" --scratch "$work" --results "$out" \
        --stage "continue-adv-cap-acc-inter-trust-sym-eq-$action" "$@"
}
stage prepare
stage prospective
stage forensic
cp "$work/base-mask" "$work/mask"
stage fit
manifest="$PWD/$ref/scratch.sha256"
(cd "$work" && shasum -a 256 -c "$manifest")
python3 scripts/equivalence-roles.py > "$out/roles.txt"
for file in "$ref"/{cases-*,oracle-*,fit-*,terms-*,train-*,roles}.txt "$ref"/rules/*.txt; do
    cmp "$file" "$out/${file#"$ref"/}"
done
stage cost
diff <(cut -d ' ' -f1-3 "$ref/cost.txt") <(cut -d ' ' -f1-3 "$out/cost.txt")
if [[ ${1:-} == --diagnostics-only ]]; then exit 0; fi
stage spent
cp "$ref/streams.txt" "$out/"
stage exam
for file in "$ref"/{spent-*,exam-*,draws}.txt; do
    cmp "$file" "$out/${file##*/}"
done
for key in {241100..241102}; do
    stage ladder --key "$key"
    diff <(cut -d ' ' -f1-7 "$ref/ladder-$key.txt") <(cut -d ' ' -f1-7 "$out/ladder-$key.txt")
done
stage play --key 241110
diff <(cut -d ' ' -f1-6 "$ref/play-241110.txt") <(cut -d ' ' -f1-6 "$out/play-241110.txt")
python3 scripts/equivalence-audit.py "$out" | tee "$out/summary.txt"
