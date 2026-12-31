#!/bin/bash
# Run from repository root after staging sources. Keep historical records read-only.
set -euo pipefail
export CARGO_BUILD_JOBS=1
cup=foundation/cup
out=work/cup
mkdir -p "$out"/{check/{work/iii,search-study/iii/records/native},rivals/{edax-reversi-4.6/bin,data},raw}
mkdir -p work/iii
if [[ ! -e work/iii/clock.txt ]]; then cp "$cup/exclusions.txt" work/iii/clock.txt; fi
cmp "$cup/exclusions.txt" work/iii/clock.txt
cp work/iii/clock.txt "$out/check/work/iii/"
for dir in neural results search-study/iii/opponent work/crossover; do
    if [[ ! -e $out/check/$dir ]]; then
        ln -s "$PWD/$dir" "$out/check/$dir"
    fi
done
(cd "$out/check" && python3 search-study/iii/opponent/check.py)
sed 's|work/iii/external.bin|work/cup/check/work/iii/external.bin|' search-study/twin/inputs.sha256 | shasum -a 256 -c -
cp work/twin/edax-reversi-4.6/bin/mEdax-armv8-a "$out/rivals/edax-reversi-4.6/bin/"
cp work/twin/data/eval.dat "$out/rivals/data/"
cp work/twin/opponent.pt "$out/rivals/"
cargo build --locked --example foundation
cargo build --release --locked --example challenge
cargo build --release --locked --manifest-path championship2/Cargo.toml
CARGO_TARGET_DIR=$PWD/championship2/target cargo build --release --locked --manifest-path "$cup/Cargo.toml"
python3 foundation/othello/build.py
python3 "$cup/ometer.py"
rustc --edition=2021 -O "$cup/audit.rs" -o "$out/audit"
