#!/bin/bash
# Run from the repository root under guard.py.
set -eu
study=search-study/iii
mkdir -p work/iii
python3 "$study/package.py"
(
cd work/iii/zero-discovery
shasum -a 256 -c SHA256SUMS
python3 replay.py
)
rustc --edition=2021 -C codegen-units=1 -O examples/discover.rs -o work/iii/discover
rustc --edition=2021 -C codegen-units=1 --test -O "$study/othello.rs" -o work/iii/rules-test
work/iii/rules-test --test-threads 1
rustc --edition=2021 -C codegen-units=1 -O "$study/othello.rs" -o work/iii/othello
python3 "$study/othello.py"
