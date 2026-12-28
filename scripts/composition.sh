#!/bin/bash
# From the three mixed pilots. Run one stage or all after cargo build --release --bin zero.
# Usage: scripts/composition.sh [all|ladder|recursive|teachers|withdraw] [threads]
set -euo pipefail
cd "$(dirname "$0")/.."
stage=${1:-all}
threads=${2:-8}
out=results/composition
work=work/recursive
zero=target/release/zero
mkdir -p "$out" "$work"
case $stage in
  all|ladder|recursive|teachers|withdraw) ;;
  *) echo 'Expected all, ladder, recursive, teachers or withdraw' >&2; exit 1 ;;
esac
if [[ $stage == all || $stage == ladder ]]; then
  scripts/direct-ladder.sh "$threads"
fi
if [[ $stage == all || $stage == recursive ]]; then
  "$zero" recursive-train --models "$work" --threads "$threads" > "$work/recursive-train.txt"
  "$zero" recursive-test --models "$work" --threads "$threads" > "$work/study.txt"
  mkdir -p "$out/graphs"
  cp "$work"/*-15-*.composition "$out/graphs/"
  cp "$work"/{recursive-train,study,effects}.txt "$out/"
fi
if [[ $stage == all || $stage == teachers ]]; then
  "$zero" teachers --save "$work/students" --threads "$threads" > "$work/teachers.txt"
  mkdir -p "$out/students"
  cp "$work"/students/student-*.policy "$out/students/"
  cp "$work/teachers.txt" "$out/"
fi
if [[ $stage == all || $stage == teachers || $stage == withdraw ]]; then
  "$zero" withdraw --students "$out/students" --threads "$threads" > "$work/withdraw.txt"
  cp "$work/withdraw.txt" "$out/"
fi
