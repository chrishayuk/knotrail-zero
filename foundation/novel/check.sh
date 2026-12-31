#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/../.."
export CARGO_BUILD_JOBS=1 RAYON_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1
D=foundation/novel
if [[ ${1:-} == --full ]]; then
  bash foundation/alpha/build.sh
  python3 foundation/invent/build.py
  python3 "$D/build.py"
  shasum -a 256 -c "$D/native.sha256"
  for stage in roots acquire freeze withdraw exam refit second ablate parents cases demo; do
    echo "Running $stage"
    /usr/bin/time -p python3 "$D/$stage.py" --check
  done
fi
python3 "$D/audit.py"
python3 "$D/lineage.py"
python3 "$D/results.py"
python3 "$D/verify_examples.py"
(cd "$D" && shasum -a 256 -c SHA256SUMS)
