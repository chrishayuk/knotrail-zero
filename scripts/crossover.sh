#!/bin/bash
# Run in a new folder. Rebuild the release examples, never replace archived outputs.
set -euo pipefail
cd "$(dirname "$0")/.."
repo=$PWD
dest=${1:-work/repeat-crossover}
if [[ ! -x work/crossover/pons ]]; then
  echo 'Build the independent referee as described in results/crossover/methods.md' >&2
  exit 1
fi
scripts/fetch-arena.sh --exam
cargo build --release --locked --examples
python3 -m unittest discover -s neural
mkdir -p "$(dirname "$dest")"
mkdir "$dest"
cd "$dest"
mkdir -p results/crossover work/crossover
for name in scripts neural target; do ln -s "$repo/$name" "$name"; done
for name in challenge championship; do ln -s "$repo/results/$name" "results/$name"; done
for name in pons 7x6.book arena.pt pons.json; do ln -s "$repo/work/crossover/$name" "work/crossover/$name"; done
out=results/crossover
lab=work/crossover
for seed in 247001 247002 247003; do
  target/release/examples/challenge fixed "$lab/K-$seed" "$seed" 32 >"$out/K-$seed-training.txt"
  for model in XS S; do
    python3 neural/train.py "$model" "$lab/$model-$seed" --generations 32 --seed "$seed" >"$out/$model-$seed-training.txt"
  done
done
for model in K XS S; do
  for g in 8 32; do python3 neural/crossover.py scaled "$model" "$g"; done
done
python3 neural/external.py
python3 neural/crossover.py external
python3 neural/cost.py
python3 neural/positions.py --solve
python3 neural/opening.py
python3 neural/handoff.py
target/release/examples/intervention >"$out/case100.txt"
target/release/examples/range >"$out/refits.txt"
python3 neural/crossover.py range
for n in 16 100; do python3 neural/crossover.py matched "$n" 0; done >"$out/cpu.txt"
for p in guided champion; do python3 neural/crossover.py matched 0 10000 "$p"; done >>"$out/cpu.txt"
for group in '' --extra; do
  pids=()
  for worker in 0 1 2 3 4 5; do
    python3 neural/clocks.py "$worker" "$group" &
    pids+=("$!")
  done
  for pid in "${pids[@]}"; do wait "$pid"; done
done
python3 neural/allocation.py
for seed in 247001 247002 247003; do
  target/release/examples/teacher "$seed"
  python3 neural/teacher.py "$seed"
done
python3 scripts/crossover-reserve.py
python3 scripts/crossover-audit.py
python3 scripts/clock-report.py
python3 scripts/opening-audit.py
python3 scripts/crossover-view.py
