#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
root=$PWD
src=${LEARN_ALPHA:-../../../knotrail-learn-qualification/LEARN-INVENT-008/engineering/crates/knotrail-learn}
mkdir -p work
if [[ ! -e work/alpha-learn ]]; then ln -s "$(cd "$src" && pwd)" work/alpha-learn; fi
(cd work/alpha-learn && shasum -a 256 -c "$root/foundation/alpha/alpha.sha256")
cargo build -j1 --offline --locked --manifest-path foundation/alpha/Cargo.toml --target-dir target --example foundation --bin zero-foundation-alpha
