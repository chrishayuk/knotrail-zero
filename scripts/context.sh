#!/bin/bash
# Read the complete 30-generation text checkpoints. No training graph changes.
set -euo pipefail
cd "$(dirname "$0")/.."
threads=${1:-8}
cargo build --release --bin zero
target/release/zero context-fit --threads "$threads"
target/release/zero context-matches --threads "$threads"
target/release/zero context-matches --threads "$threads" --confirm
target/release/zero context-test --threads "$threads"
python3 scripts/context-audit.py
