#!/bin/bash
# Build Zero Arena: the Rust library, its tests, the app and its tests.
set -euo pipefail
cd "$(dirname "$0")/.."
out="$PWD/target"
export MACOSX_DEPLOYMENT_TARGET=14.0
CARGO_TARGET_DIR="$out/arena" cargo test --release --manifest-path arena/bridge/Cargo.toml
CARGO_TARGET_DIR="$out/arena" cargo build --release --manifest-path arena/bridge/Cargo.toml
cd arena
swift=(--disable-sandbox --scratch-path "$out/arena-swift")
ZERO_ARENA_PLAYERS="$PWD/Players" swift test "${swift[@]}"
swift build "${swift[@]}" -c release
app="$out/Zero Arena.app"
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources/Players"
cp Info.plist "$app/Contents/"
cp Players/* "$app/Contents/Resources/Players/"
cp ../results/championship/{direct,guided,champion}.model "$app/Contents/Resources/Players/"
mkdir -p "$app/Contents/Resources/Neural"
cp ../neural/{serve.py,player.py,external.py,arena_server.py,XS.npz,S.npz,M.npz} "$app/Contents/Resources/Neural/"
if [[ -f ../work/crossover/arena.pt ]]; then
  cp ../work/crossover/arena.pt "$app/Contents/Resources/Neural/"
fi
cp "$out/arena-swift/release/ZeroArena" "$app/Contents/MacOS/"
codesign --force --sign - "$app"
codesign --verify --strict "$app"
echo "$app"
