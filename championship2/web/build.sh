#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export CC_wasm32_wasip1="$PWD/zig-cc" AR_wasm32_wasip1="$PWD/zig-ar"
export RUSTFLAGS="-C target-feature=+simd128 --remap-path-prefix=$HOME=~"
export ZIG_GLOBAL_CACHE_DIR="$PWD/target/zig"
export CARGO_TARGET_DIR="$PWD/target"
# Preserve the frozen native sources. WASI lacks the thread CPU clock used
# by the benchmarking module. No clocks participate in fixed-work play.
stage="$PWD/target/browser"
mkdir -p "$stage"/{src,examples,results/{championship,championship2},championship2/web}
cp ../../Cargo.toml "$stage"
cp ../../src/*.rs "$stage/src"
for dir in ../../src/*/; do
    if [[ "$dir" != ../../src/bin/ ]]; then cp -R "${dir%/}" "$stage/src/"; fi
done
sed 's/libc::CLOCK_THREAD_CPUTIME_ID/libc::CLOCK_MONOTONIC/' ../../src/arena.rs >"$stage/src/arena.rs"
cp -R ../../examples/relations "$stage/examples"
cp ../../results/championship/{guided,champion}.model "$stage/results/championship/"
cp ../../results/championship2/{compact.bin,filter.rules} "$stage/results/championship2/"
cp -R ../src ../Cargo.toml "$stage/championship2/"
cp -R src Cargo.toml Cargo.lock "$stage/championship2/web/"
cargo build --manifest-path "$stage/championship2/web/Cargo.toml" --release --locked --offline --lib --target wasm32-wasip1 -j2
cp target/wasm32-wasip1/release/zero_iii_web.wasm ../../results/championship2/zero-iii.wasm
chmod 644 ../../results/championship2/zero-iii.wasm
