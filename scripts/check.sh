#!/bin/bash
# Build everything and run every test. Fails on the first failure.
# With --arena also the macOS app.
set -euo pipefail
cd "$(dirname "$0")/.."
max_lines=800
long=$(git ls-files -co --exclude-standard '*.rs' '*.swift' '*.sh' '*.h' | while read -r f; do
  if [ -f "$f" ]; then echo "$(wc -l < "$f") $f"; fi
done | awk -v max=$max_lines '$1 > max')
if [ -n "$long" ]; then
  echo "FILES OVER $max_lines LINES:"
  echo "$long"
  exit 1
fi
cargo fmt --check
cargo clippy --release --all-targets -- -D warnings 2>&1 | tail -1
mkdir -p work
cargo build --release --all-targets 2>&1 | tail -3
cargo test --release 2>&1 | tee work/test.log | grep -E "^test result|FAILED|panicked" || true
if grep -q "FAILED\|panicked\|^error" work/test.log; then
  echo "TESTS FAILED"
  exit 1
fi
echo "ALL TESTS PASSED: $(grep -c '\.\.\. ok' work/test.log) tests"
if [ "${1:-}" = "--arena" ]; then
  arena/build.sh
fi
