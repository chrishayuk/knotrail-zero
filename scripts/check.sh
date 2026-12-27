#!/bin/bash
# Build everything and run every test. Fails on the first failure.
set -euo pipefail
cd "$(dirname "$0")/.."
cargo build --release --all-targets 2>&1 | tail -3
cargo test --release 2>&1 | tee work/test.log | grep -E "^test result|FAILED|panicked" || true
if grep -q "FAILED\|panicked" work/test.log; then
  echo "TESTS FAILED"
  exit 1
fi
echo "ALL TESTS PASSED: $(grep -c '\.\.\. ok' work/test.log) tests"
