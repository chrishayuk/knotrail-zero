#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
unset PYTHONOPTIMIZE
export CARGO_BUILD_JOBS=1 RAYON_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
d=foundation/alpha
bash "$d/build.sh"
cargo test -j1 --manifest-path "$d/Cargo.toml" --target-dir target --locked --offline --lib
python3 foundation/cycle.py
python3 "$d/acquire_games.py"
python3 "$d/refit.py"
python3 foundation/ancestry/check_ancestry.py --offline
python3 "$d/origin_replay.py"
python3 foundation/retain/audit.py
python3 foundation/retain/replay.py --all
python3 "$d/paths.py" retain
python3 foundation/coexist/audit.py
python3 foundation/coexist/confirm.py
python3 "$d/paths.py" coexist
if [[ ${1:-} == history ]]; then
    mkdir -p work/viii
    python3 foundation/history.py
    python3 "$d/historical.py"
fi
git diff --exit-code -- foundation/ancestry/results foundation/coexist/results foundation/retain/results
