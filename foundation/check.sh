#!/usr/bin/env bash
# Run from the repository root. Use a clean checkout for the optional historical builders.
set -euo pipefail
export CARGO_BUILD_JOBS=1 RAYON_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
mkdir -p work
cargo build --locked --example foundation
cargo build --locked --release --manifest-path championship2/Cargo.toml
python3 foundation/inventory.py | cmp - foundation/results/inventory.tsv
python3 foundation/othello/build.py
python3 foundation/verify_players.py
node championship2/web/verify.mjs
python3 foundation/qualification.py
python3 foundation/cycle.py
python3 foundation/check_books.py
if [[ ${1:-} == history ]]; then
    cargo build --locked --lib --release
    manifest=$(cargo metadata --locked --format-version 1 | python3 -c 'import json,sys,pathlib; print(next(pathlib.Path(p["manifest_path"]).parents[2]/"convert/Cargo.toml" for p in json.load(sys.stdin)["packages"] if p["name"]=="knotrail-learn"))')
    cargo build --locked --release --manifest-path "$manifest" --target-dir "$PWD/work/convert"
    python3 search-study/vi/prepare.py
    python3 search-study/vii/transfer/build_native.py
    python3 foundation/history.py
fi
