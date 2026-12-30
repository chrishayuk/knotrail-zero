#!/bin/sh
set -eu
d=search-study/twin
export RAYON_NUM_THREADS=1
ruff check "$d" search-study/intuition
ruff format --check "$d" search-study/intuition/audit.py
rustfmt --check --edition 2021 --config skip_children=true "$d/driver.rs" "$d/othello.rs"
shasum -a 256 -c "$d/inputs.sha256"
python3 search-study/intuition/audit.py
python3 "$d/transfer_check.py"
python3 "$d/replicas.py"
python3 "$d/reference.py"
python3 "$d/endcheck.py"
python3 "$d/scorecard.py"
python3 "$d/coverage.py"
