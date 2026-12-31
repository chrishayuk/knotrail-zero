#!/bin/bash
# Run in the dedicated checkout. Each completed teaching shard is immutable.
set -euo pipefail
cd "$(dirname "$0")/../.."
export CARGO_BUILD_JOBS=1 RAYON_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1
unset PYTHONOPTIMIZE
p=foundation/progressive
mkdir -p work/progressive
python3 "$p/protocol.py" o --roots
python3 "$p/teach.py" o
python3 "$p/play.py" o
python3 "$p/assess.py" o
python3 "$p/noise.py" o
python3 "$p/diagnose.py"
python3 "$p/analyse.py"
python3 "$p/verify.py"
python3 "$p/native.py" o
python3 "$p/contrast.py"
python3 "$p/roles.py"
python3 "$p/once.py" o
python3 "$p/finish.py" o
python3 "$p/proofs.py"
python3 "$p/ablate.py" o
python3 "$p/explorer.py"
