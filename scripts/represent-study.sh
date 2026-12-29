#!/bin/bash
# Diagnostic only. Complete the privileged preparation first.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p work/represent
export PYTHONPATH="scripts:neural"
shasum -a 256 -c results/privileged/diagnostics.sha256
grep '/path-' results/zero-iii/rebuild.sha256 | shasum -a 256 -c -
cargo build --release --locked --offline --example represent --example challenge
python3 scripts/represent_starts.py
python3 scripts/represent_data.py
shasum -a 256 -c results/represent/examples.sha256
for arm in additive local whole separated recursive columns; do
    target/release/examples/represent fit "$arm" 1024
done
for arm in whole recursive; do
    for size in 32 128 512; do
        target/release/examples/represent fit "$arm" "$size"
    done
    target/release/examples/represent refit "$arm" 1024 >"work/represent/$arm-loss.csv"
done
python3 scripts/represent_structure.py
python3 scripts/represent_reduce.py
python3 scripts/represent_audit.py
python3 scripts/represent_capacity.py
python3 scripts/represent_links.py fit
for seed in 306011 306012 306013; do
    python3 neural/represent_control.py "$seed" >"work/represent/net-$seed.log"
done
python3 scripts/represent_models.py
shasum -a 256 -c results/represent/players.sha256
python3 neural/represent_cost.py
python3 neural/represent_exam.py matches
python3 neural/represent_exam.py positions
python3 neural/represent_exam.py opponent
python3 scripts/represent_report.py
python3 scripts/represent_links.py exam
python3 scripts/represent_inspect.py
python3 scripts/represent_plot.py
python3 scripts/represent_more_starts.py
target/release/examples/represent refit local 1024 >work/represent/local-loss.csv
shasum -a 256 -c results/represent/local.sha256
python3 neural/represent_extra.py
shasum -a 256 -c results/represent/freeze.sha256
