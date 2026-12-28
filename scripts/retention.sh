#!/bin/bash
# Requires the three original mixed-start pilots. Research outputs only.
set -euo pipefail
cd "$(dirname "$0")/.."
stage=${1:-all}
threads=${2:-8}
run_zero() {
  target/release/zero "retain-$1" --threads "$threads"
}
case "$stage" in
  all)
    cargo build --release --bin zero
    run_zero data
    run_zero trace
    run_zero games
    run_zero fit
    scripts/retention-long.sh 6
    scripts/retention-long.sh 3
    run_zero long
    run_zero test
    run_zero orders
    run_zero confirm
    python3 scripts/retention-audit.py
    python3 scripts/retention-explorer.py
    ;;
  data|trace|games|fit|long|test|orders|confirm) run_zero "$stage" ;;
  *) echo "Expected all, data, trace, games, fit, long, test, orders or confirm" >&2; exit 1 ;;
esac
