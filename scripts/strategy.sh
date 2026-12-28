#!/bin/bash
# Requires the archived pilots, joint 100-generation runs, and future study.
set -euo pipefail
cd "$(dirname "$0")/.."
work=${WORK:-work/strategy}
out=${OUT:-results/strategy}
threads=${THREADS:-8}
if [[ -e "$work/groups-1-8.knotrail" || -e "$out/groups-1-8.txt" ]]; then
  echo "Use fresh WORK and OUT directories for a new study" >&2
  exit 1
fi
cargo build --release --bin zero
run_stage() {
  local stage="$1"
  shift
  target/release/zero "strategy-$stage" --work "$work" --out "$out" --threads "$threads" "$@"
}
run_stage groups
target/release/zero strategy-groups --work "$work/repeat" --out "$out/repeat" --threads "$threads" --stream 992016
run_stage slow
run_stage slow --joint
run_stage confirm
run_stage fit
run_stage trace
run_stage proof
python3 scripts/strategy-audit.py "$out"
python3 scripts/strategy-case.py "$out"
