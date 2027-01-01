#!/bin/sh
# Test the browser engine, build it, and put it with its players into a checkout of the site.
# web/build.sh SITE [HISTORY_DIR]
# Needs zig for the C in SQLite, rustup target add wasm32-wasip1, and Python with NumPy and PyTorch.
set -e
cd "$(dirname "$0")"
site=$(cd "$1" && pwd)
jobs=${CARGO_BUILD_JOBS:-3}
python3 -B data.py unused players
cargo test --release --locked -j "$jobs"
# The native source is frozen, and WASI has no processor clock. So the browser is
# built from a copy, where the time is the time on the wall.
stage="$PWD/target/browser"
rm -rf "$stage"
mkdir -p "$stage/results" "$stage/web"
cp ../Cargo.toml "$stage/"
cp -R ../src ../examples "$stage/"
rm -rf "$stage/src/bin"
cp -R ../results/championship ../results/championship2 "$stage/results/"
sed 's/libc::CLOCK_THREAD_CPUTIME_ID/libc::CLOCK_MONOTONIC/' ../src/arena.rs > "$stage/src/arena.rs"
cp -R src Cargo.toml Cargo.lock "$stage/web/"
CC_wasm32_wasip1="$site/playground/cc/zig-cc" AR_wasm32_wasip1="$site/playground/cc/zig-ar" RUSTFLAGS="-C target-feature=+simd128 --remap-path-prefix=$HOME=~" \
	CARGO_TARGET_DIR="$PWD/target" cargo build --manifest-path "$stage/web/Cargo.toml" --release --locked --lib --target wasm32-wasip1 -j "$jobs"
out="$site/public/zero"
mkdir -p "$out/players" "$site/src/data/zero"
cp target/wasm32-wasip1/release/zero_web.wasm "$out/zero.wasm"
for name in direct guided champion studied; do cp "players/$name.model" "$out/players/$name.txt"; done
cp players/XS.net players/S.net "$out/players/"
cp players/cases.json "$site/src/data/zero/cases.json"
python3 board.py "$site"
python3 championship.py "$site"
if [ -n "$2" ]; then python3 evolution.py "$2" "$site"; fi
python3 - "$out" "$site/src/data/zero/build.json" <<'END'
import hashlib, json, subprocess, sys
from pathlib import Path
out = Path(sys.argv[1])
git = lambda *a: subprocess.run(["git", *a], capture_output=True, text=True, check=True).stdout.strip()
lock = Path("Cargo.lock").read_text()
knotrail = lock.split('name = "knotrail"\nversion = "')[1].split('"')[0]
files = {str(p.relative_to(out)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.rglob("*")) if p.is_file()}
Path(sys.argv[2]).write_text(json.dumps(dict(commit=git("rev-parse", "HEAD"), clean=not git("status", "--porcelain"), knotrail=knotrail, files=files), indent="\t") + "\n")
END
