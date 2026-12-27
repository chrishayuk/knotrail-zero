#!/bin/bash
# The learning loop at full size, on the released Knotrail or on another
# checkout of it. All 30 players and the held-out positions must have the
# digests in bench/full-loop. About half an hour on 11 threads.
# usage: scripts/full-loop.sh DIR [PATH_OF_A_KNOTRAIL_CHECKOUT]
# DIR gets the repository of the loop. If it is there already, the loop goes
# on from it. The number of threads changes the time and nothing else.
set -euo pipefail
cd "$(dirname "$0")/.."
dir=$1
engine=${2:-}
threads=${THREADS:-11}
sums=$PWD/bench/full-loop/SHA256SUMS
setup=(--policy --game connect-four --seed 1 --games 2000 --sims 300 --threads "$threads")
generations=30
target=target
options=()
if [ -n "$engine" ]; then
  target=target/full-loop-engine
  options=(--config "patch.\"https://github.com/chrishayuk/knotrail\".knotrail.path=\"$engine\"")
  # Another engine must not change the lock file of the released one, and two
  # runs at once would put back each other's.
  mkdir -p target
  if ! mkdir target/perf-running; then
    echo "another run is under way, or remove target/perf-running" >&2
    exit 1
  fi
  lock=$(mktemp)
  cp Cargo.lock "$lock"
  trap 'cp "$lock" Cargo.lock; rm -f "$lock"; rmdir target/perf-running' EXIT
fi
cargo build --release --bin zero --target-dir "$target" ${options[@]+"${options[@]}"}
mkdir -p "$dir"
$target/release/zero learn "${setup[@]}" --generations $generations --out "$dir" | tee "$dir/run.log" | grep "opened in\|^done"
$target/release/zero export "${setup[@]}" --out "$dir" --to "$dir/text"
files=$(wc -l < "$sums" | tr -d ' ')
# A line that shasum cannot read is no failure to it, so the files that agree
# are counted.
(cd "$dir/text" && shasum -a 256 -c "$sums") > "$dir/compared.log" 2>&1 || true
if [ "$(grep -c ': OK$' "$dir/compared.log")" = "$files" ]; then
  echo "SAME: $files files"
else
  grep -v ': OK$' "$dir/compared.log" >&2
  echo "DIFFERENT" >&2
  exit 1
fi
