#!/bin/bash
# Take a new immutable local snapshot from a quiescent work tree.
set -euo pipefail
cd "$(dirname "$0")/.."
name=${1:?choose a new archive name}
[[ $name =~ ^[a-zA-Z0-9_-]+$ ]] || exit 1
base=work/archives
mkdir -p "$base"
build="$base/build-$name"
mkdir -m 700 "$build"
mkdir "$build/.cargo"
git bundle create "$build/zero.bundle" HEAD
git bundle verify "$build/zero.bundle"
cargo vendor --offline --locked --versioned-dirs "$build/vendor" | sed "s@$build/vendor@vendor@" > "$build/.cargo/config.toml"
python3 scripts/history-archive.py create "$base/$name" "$build"
(cd "$base/$name" && shasum -a 256 -c SHA256SUMS)
