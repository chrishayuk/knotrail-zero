#!/bin/bash
# Scratch-only numerical diagnostic. Run in a clean checkout with local assessment assets.
set -euo pipefail
cd "$(dirname "$0")/.."
export VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1
mkdir -p work/privileged work/zero-iii work/investigate
cargo build --release --locked --offline --example direct_games --example investigate_search \
  --example privileged_features --example challenge
for seed in 301001 301002 301003; do
    if [[ ! -f work/zero-iii/path-$seed.txt ]]; then
        target/release/examples/direct_games "$seed" >"work/zero-iii/path-$seed.txt"
    fi
done
grep '/path-' results/zero-iii/rebuild.sha256 | shasum -a 256 -c -
for seed in 301001 301002 301003; do
    if [[ ! -f work/investigate/binary-$seed-4.bin ]]; then
        if [[ ! -f work/investigate/bank-$seed.txt ]]; then
            target/release/examples/investigate_search "$seed" >"work/investigate/bank-$seed.txt"
        fi
        grep "/bank-$seed.txt" results/investigate/rebuild.sha256 | shasum -a 256 -c -
        PYTHONPATH=scripts python3 - "$seed" <<'PY'
import sys
from investigate import Bank, static, bits, lab
seed = int(sys.argv[1])
b = Bank(seed)
use = b.stage < 4
edges = static(b.value[use], b.legal[use], "binary")
(edges * bits).sum((1,2)).astype("<u8").tofile(lab/f"binary-{seed}-4.bin")
PY
    fi
done
grep 'binary-.*-4.bin' results/investigate/rebuild.sha256 | shasum -a 256 -c -
python3 scripts/privileged_starts.py
python3 scripts/privileged_data.py
for width in 576 480; do
    python3 scripts/privileged_fit.py "$width" 0
done
for seed in 301001 301002 301003; do
    python3 scripts/privileged_fit.py 576 "$seed"
done
python3 scripts/privileged_freeze.py
shasum -a 256 -c results/privileged/diagnostics.sha256
python3 neural/privileged_exam.py
python3 scripts/privileged_transfer.py
python3 scripts/privileged_report.py
for seed in 301001 301002 301003; do
    python3 scripts/privileged_scale.py "$seed"
done
python3 scripts/privileged_scale.py
python3 scripts/privileged_plot.py
shasum -a 256 -c results/privileged/freeze.sha256
