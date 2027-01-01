#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
export CARGO_BUILD_JOBS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 RAYON_NUM_THREADS=1
D=foundation/invent
mkdir -p work/invent
if [[ ${1:-} == --full ]]; then
  shasum -a 256 -c "$D/native.sha256"
  bash foundation/alpha/build.sh
  python3 "$D/build.py"
  python3 "$D/arena_data.py" source
  python3 "$D/learn.py"
  python3 "$D/arena_data.py" target
  python3 "$D/transfer.py"
  python3 "$D/exam.py"
  python3 "$D/specialise.py"
  python3 "$D/replication.py" fit
  python3 "$D/replication.py" play
fi
python3 "$D/audit.py"
python3 "$D/summary.py"
python3 "$D/repair.py"
python3 "$D/witness.py"
