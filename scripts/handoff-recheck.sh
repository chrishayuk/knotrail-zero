#!/bin/bash
# Starting with CAPABILITY's checked inputs, reconstruct the later training
# runs in an empty tree. Rebuild spent IDs, never draw a fresh panel.
set -euo pipefail
cd "$(dirname "$0")/.."
source_root=$PWD
verify_only=false
if [[ ${1:-} == --verify-only ]]; then
    verify_only=true
    shift
fi
target=${1:?choose a reconstruction directory}
if [[ $verify_only == true ]]; then
    cd "$target"
    [[ $PWD != "$source_root" && -d work && -d results ]]
else
    initial=$(cd "${2:-.}" && pwd)
    cargo build --offline --locked --release --bin zero
    mkdir "$target"
    cd "$target"
    mkdir results work
    for study in adversary specialise; do
        ln -s "$initial/results/$study" results/
    done
    ln -s "$initial/work/achievable" work/
    ln -s "$initial/work/specialise" work/
    mkdir results/achievable
    ln -s "$initial/results/achievable/sixth" results/achievable/
fi
shasum -a 256 -c "$source_root/results/achievable/exclusions.sha256"
prior=achievable
for study in realise handoff handoff-replica; do
    if [[ $verify_only == false ]]; then
        cp "$source_root/results/$prior/"{streams,draws}.txt "results/$prior/"
        case $study in
            realise) actions="past extension-fit" ;;
            handoff) actions="handoff-past handoff-fit" ;;
            handoff-replica) actions="replica-past replica-fit" ;;
        esac
        for action in $actions; do
            "$source_root/target/release/zero" select --stage "continue-adv-cap-$action" \
                --threads "${THREADS:-3}" --scratch "work/$study" --results "results/$study"
        done
    fi
    for name in streams draws; do
        cmp "$source_root/results/$prior/$name.txt" "results/$prior/$name.txt"
    done
    shasum -a 256 -c "$source_root/results/$study/exclusions.sha256"
    python3 - "$source_root" "$study" <<'PY'
import filecmp
from pathlib import Path
import sys

root, study = sys.argv[1:]
rows = [p for p in (Path("results") / study).rglob("*.txt")
        if p.name not in {"streams.txt", "draws.txt"}]
expected = {"realise": 30, "handoff": 12, "handoff-replica": 132}
if len(rows) != expected[study]:
    raise ValueError(f"Incomplete outputs for {study}")
for path in rows:
    if not filecmp.cmp(path, Path(root) / path, shallow=False):
        raise ValueError(path)
print("Identical fit artifacts", study, len(rows))
PY
    prior=$study
done
