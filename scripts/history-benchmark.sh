#!/bin/bash
# Run from a clean restoration. Build from the bundle with an empty Cargo
# home, export a COPY of the 30-generation DB and replay the 380-case study.
set -euo pipefail
cd "$1"
restored=$PWD
test -f build/zero.bundle
mkdir benchmark
git clone -q build/zero.bundle benchmark/zero
cd benchmark/zero
git rev-parse HEAD
cp -R "$restored"/build/{vendor,.cargo} .
CARGO_HOME="$restored/benchmark/empty-home" cargo build --frozen --release --bin zero
mkdir -p work/c4-stored-1 work/adversary
cp "$restored"/work/c4-stored-1/learning.knotrail* work/c4-stored-1/
target/release/zero export --policy --game connect-four --seed 1 --games 2000 --sims 300 --threads 6 --out work/c4-stored-1 --to work/export
(cd work/export && shasum -a 256 -c ../../bench/full-loop/SHA256SUMS)
cp "$restored"/work/adversary/prior-{0,1} work/adversary/
target/release/zero select --stage continue-adv-detail --scratch work/adversary --results work/recheck --threads 6
cmp work/recheck/interventions.txt results/adversary/interventions.txt
shasum -a 256 work/recheck/interventions.txt
