# Reproduce the Othello readout experiment

Run from the repository root. Tests used macOS, Python 3.12.2, NumPy 2.4.2,
Rust 1.98.0 and the existing port generator. Keep Python assertions enabled.
The macOS guard runs a single CPU worker at nice 17. It checks pressure,
free space and other processes and pauses its own job under load. Use the
commands in sequence. No network or external opponent service is needed.

```sh
set -e
s=search-study/use
guard=search-study/iii/guard.py
(cd "$s" && shasum -a 256 -c SHA256SUMS)
for step in build teacher oracle match repeat cross readout late example consequence trace audit
do
    python3 "$guard" python3 "$s/$step.py"
done
export RAYON_NUM_THREADS=1
ruff check "$s"
ruff format --check "$s"
rustfmt --edition 2021 --check "$s"/*.rs
clippy-driver --edition 2021 --emit metadata -Dwarnings -A clippy::manual_isolate_lowest_one work/use/port/main.rs -o work/use/check.rmeta
```

The original port and the new driver are generated in work/use/port.
Checks reuse transcripts and verify tables. The audit also reruns the
3,840 primary games from the final binary, compares scores and masks
between Python and Rust, checks training feature scores against inference
and checks sampled exact labels. Exact four-empty enumeration is repeated
for the full width panel in late.py. The oracle and endgame checks are
separate diagnostics. Neither fitting nor model selection reads them.

## Full regeneration

In a disposable local checkout with both original championship tags,
move search-study/use/results aside and create an empty directory there.
Keep all earlier experiments intact. From the repository root run

```sh
set -e
s=search-study/use
for step in build teacher fit control match repeat cross oracle readout late example consequence trace audit
do
    python3 search-study/iii/guard.py python3 "$s/$step.py" run
done
(cd "$s" && shasum -a 256 -c SHA256SUMS)
```

Existing results are immutable inputs to a replay. The fit and control
steps recompute coefficients and compare files if present. Floating-point
reductions and gzip bytes may vary by platform. Use the archived policies
for implementation comparisons. The control script adds a separate
ordinary gated fit after the first panel, leaving all primary fits untouched.

## File guide

* train-K.gz holds game number, ply, mover and opponent bitboards, then
  legal action and visit count pairs. Position zero is A1. A pass is 64.
  We skip positions with fewer than two alternatives during fitting.
* fit-K.json includes all four original layouts. Each rule is an array
  of gate, weight, first offset index, first observation code, second
  offset index and second code. A second index of −1 means a single test.
  policy-K.txt and control-K.txt prefix each line with 0 for the ordinary
  control or 1 for the frozen consumer. The consumer is identical in both.
* PROBES in play.rs and sites in fit.py specify row and column offsets.
  Each rule contributes its weight times the fraction of the eight square
  symmetries that match. Codes 0 through 5 test outside, empty, own, other,
  predicted persistent own and predicted persistent other. Marked discs
  still match ordinary ownership tests. Gates 0 through 4 mean always,
  at most half full, over half full, at most three quarters full and
  over three quarters full. No candidate move is executed to compute scores.
* games-K.gz and repeatB-K.gz game rows give ID, arm in CSV table order
  from zero, side, twice points and the entire game as hex bytes. Probe
  rows include ID, side, ply after opening, mover bits, other bits, predicted
  bits and per-action scores. Match seeds pair opposite roles by opening
  and share per-turn random streams across arms. A draw is half a point.
* oracle-K.gz contains the old full player turns with extra deductions
  and game-level values. Turn fields give ID, side, ply after opening,
  empties, mechanism index in bottleneck.csv, nearby actions, extra cells,
  full move, short move, full value, short value and best value. A 9 is
  outside the solved slice. Game rows end with the size of the memo table.
* crossN.gz has JSON rows of opening number, history, selected side and
  zero-based game path with −1 for pass. exact-N.gz pairs each path with
  its legal move values from the mover's perspective. The -1 key denotes
  a pass or terminal outcome. Scores average ties uniformly in this test.

## Additional diagnostics

consequence.py uses the inspect mode for the archived 2,103 late turns.
It checks all old chosen values against the earlier exact solver pass.
swings.json stores the first remote improvement and deterioration with
unique leaders. Both receive a second solution from the independent
Python rules. trace.py enumerates the smallest sufficient additions
to the scorer inputs, tests the actual frozen continuation after every
initial move against every defence, and emits the exact refutation of
6077. refutation.json lists values from the perspective of each mover.
The score intervention in example.py checks the neutral case separately.
