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
CC_wasm32_wasip1="$site/playground/cc/zig-cc" AR_wasm32_wasip1="$site/playground/cc/zig-ar" RUSTFLAGS="-C target-feature=+simd128 --remap-path-prefix=$HOME=~" \
	cargo build --release --locked --lib --target wasm32-wasip1 -j "$jobs"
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
files = {str(p.relative_to(out)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.rglob("*")) if p.is_file()}
Path(sys.argv[2]).write_text(json.dumps(dict(commit=git("rev-parse", "HEAD"), clean=not git("status", "--porcelain"), knotrail="0.8.0", files=files), indent="\t") + "\n")
END
