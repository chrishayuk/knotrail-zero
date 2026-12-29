#!/bin/bash
# Build the browser program: tactic/web/build.sh OUTPUT.wasm
# Needs zig for the C in SQLite, and rustup target add wasm32-wasip1.
set -euo pipefail
out=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
cd "$(dirname "$0")"
tools=$(cd ../../championship2/web && pwd)
export CC_wasm32_wasip1="$tools/zig-cc" AR_wasm32_wasip1="$tools/zig-ar"
export CARGO_TARGET_DIR="$PWD/target" ZIG_GLOBAL_CACHE_DIR="$PWD/target/zig"
# Names of private folders do not belong in a published program.
root=$(cd ../.. && pwd)
export RUSTFLAGS="-C target-feature=+simd128 --remap-path-prefix=$HOME=~ --remap-path-prefix=$HOME/.rustup=rustup --remap-path-prefix=$HOME/.cargo=cargo --remap-path-prefix=$root=zero --remap-path-prefix=$PWD/target/browser=zero"
# The frozen sources stay as they are. WASI has no thread CPU clock, and nothing here reads one.
stage="$PWD/target/browser"
rm -rf "$stage"
mkdir -p "$stage"/{examples,results/championship,results/championship2,championship2,tactic/web}
cp ../../Cargo.toml "$stage"
cp -R ../../src "$stage/src"
rm -rf "$stage/src/bin"
sed 's/libc::CLOCK_THREAD_CPUTIME_ID/libc::CLOCK_MONOTONIC/' ../../src/arena.rs >"$stage/src/arena.rs"
cp -R ../../examples/relations "$stage/examples"
cp ../../results/championship/{guided,champion}.model "$stage/results/championship/"
cp ../../results/championship2/{compact.bin,filter.rules} "$stage/results/championship2/"
cp -R ../../championship2/{src,Cargo.toml} "$stage/championship2/"
cp -R ../src ../Cargo.toml "$stage/tactic/"
cp -R src Cargo.toml Cargo.lock "$stage/tactic/web/"
cargo build --manifest-path "$stage/tactic/web/Cargo.toml" --release --locked --lib --target wasm32-wasip1 -j "${CARGO_BUILD_JOBS:-3}"
cp target/wasm32-wasip1/release/zero_tactic_web.wasm "$out"
chmod 644 "$out"
