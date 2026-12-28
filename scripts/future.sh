#!/bin/bash
# The mixed-start pilot exports and context study are prerequisites.
set -euo pipefail
cd "$(dirname "$0")/.."
work=${WORK:-work/future}
out=${OUT:-results/future}
threads=${THREADS:-8}
if [[ -e "$work/pairs-1-8.knotrail" || -e "$out/pairs-1-8.txt" ]]; then
  echo "Choose fresh WORK and OUT directories to keep earlier trials intact." >&2
  exit 1
fi
for seed in 1 2 3; do
  for f in work/retention/"$seed"/{8,11,15}.policy results/context/models/"$seed"-{early,late,average}.model; do
    if [[ ! -f $f ]]; then echo "Missing $f" >&2; exit 1; fi
  done
done
cargo build --release --bin zero
for stage in pairs streams test confirm force reacquire select whole; do
  target/release/zero "future-$stage" --work "$work" --out "$out" --threads "$threads"
done
python3 scripts/future-audit.py "$out"
