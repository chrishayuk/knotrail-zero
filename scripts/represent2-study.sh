#!/bin/bash
# Run from the historical Zero checkout. No branch, player or old result is modified.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH="scripts:neural"
export CARGO_BUILD_JOBS=1
root=results/represent2
lab=work/represent2
mode=${1:-verify}
case "$mode" in
  verify)
    python3 scripts/represent2_integrity.py check
    exit ;;
  prepare|replicate|full) ;;
  *) echo 'Choose verify, prepare, replicate or full' >&2; exit 2 ;;
esac
old="$PWD"
mkdir -p work
sandbox=$(mktemp -d "$old/work/represent2-reproduction-XXXXXXXX")
echo "Isolated run in $sandbox"
# Only immutable, earlier campaign data is shared. All new evidence goes here.
git archive HEAD -- Cargo.lock Cargo.toml src examples scripts neural results ':!results/represent2' | tar -x -C "$sandbox"
mkdir -p "$sandbox/$root" "$sandbox/$lab"
cp "$root"/*.md "$sandbox/$root/"
for d in represent privileged crossover zero-iii; do
  test -d "work/$d"
  ln -s "$old/work/$d" "$sandbox/work/$d"
done
cd "$sandbox"
shasum -a 256 -c results/represent/freeze.sha256 >"$lab/prior.log"
for list in examples players local; do
  shasum -a 256 -c "results/represent/$list.sha256" >>"$lab/prior.log"
done
python3 scripts/represent2_starts.py
cp work/represent/examples.txt "$lab/"
cmp "$old/$root/openings.txt" "$root/openings.txt"
cargo build --locked --offline --release --example challenge --example represent \
  --example relations --example relations_self --example relations_panel \
  --example relations_distribution --example relations_horizon \
  --example relations_filter --example relations_audit --example relations_schedule
if [[ $mode == prepare ]]; then exit; fi
if [[ $mode == replicate ]]; then
  python3 scripts/represent2_repeat.py "$old"
  exit
fi
# Sequence of the full study. Time columns are local measurements.
python3 scripts/represent2_depth.py
python3 scripts/represent2_scores.py
python3 scripts/represent2_mine.py
python3 scripts/represent2_audit.py
python3 scripts/represent2_replication.py
python3 scripts/represent2_fit.py first spatial linked arity condition larger duels
python3 scripts/represent2_rules.py
python3 scripts/represent2_scale.py curves negative histories repeats
python3 scripts/represent2_history.py
python3 scripts/represent2_capacity.py
python3 scripts/represent2_dev.py
python3 scripts/represent2_pack.py packing single.diag.initial pair-256.diag.initial \
  triple-256.diag.initial spread.diag.initial five-256.diag.initial six-256.diag.initial \
  raw.diag mixed.diag.initial spread-8.diag.initial spread-32.diag.initial \
  spread-128.diag.initial spread-512.diag.initial
python3 scripts/represent2_compact.py
python3 scripts/represent2_expanded.py
python3 scripts/represent2_nominate.py nominate replicas
python3 neural/represent2_control.py fit > "$lab/control.log"
python3 scripts/represent2_small.py train
python3 neural/represent2_small.py fit > "$lab/mini.log"
python3 scripts/represent2_small.py freeze dev
python3 scripts/represent2_panel.py collect
python3 scripts/represent2_self.py plan
python3 scripts/represent2_self.py generate
python3 scripts/represent2_transfer.py
python3 scripts/represent2_freeze.py
cmp "$old/$root/players.sha256" "$root/players.sha256"
python3 scripts/represent2_panel.py label
python3 neural/represent2_exam.py positions proofs arena mcts
python3 scripts/represent2_report.py games positions proofs
python3 scripts/represent2_coexist.py
python3 scripts/represent2_verify.py
python3 scripts/represent2_replay.py
python3 scripts/represent2_impact.py
python3 scripts/represent2_small.py fresh
python3 neural/represent2_cost.py
python3 scripts/represent2_learning.py
python3 neural/represent2_steps.py fit assess
python3 scripts/represent2_coverage.py generate prepare
python3 scripts/represent2_eight.py starts
python3 scripts/represent2_coverage.py fit
python3 scripts/represent2_horizon.py
python3 scripts/represent2_certificate.py
python3 scripts/represent2_contrasts.py
python3 scripts/represent2_horizon_exam.py
python3 scripts/represent2_eight.py execute verify
python3 scripts/represent2_filter.py freeze panels matches
python3 scripts/represent2_filter_check.py
python3 scripts/represent2_consequence.py
python3 scripts/represent2_bounds.py
python3 scripts/represent2_renewal.py plan stream models
python3 scripts/represent2_renewal_exam.py emergence matches results panels
python3 scripts/represent2_factorial.py
python3 scripts/represent2_schedule.py
python3 neural/represent2_prefix.py
python3 scripts/represent2_bridge.py
python3 scripts/represent2_labels.py fit
python3 scripts/represent2_label_exam.py
python3 scripts/represent2_label_repeat.py fit
python3 scripts/represent2_label_exam.py repeat
python3 scripts/represent2_inspect.py
python3 scripts/represent2_integrity.py counts
python3 scripts/represent2_integrity.py compare "$old"
