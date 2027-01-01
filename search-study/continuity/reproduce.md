# Replaying CONTINUITY

Run from the repository root with Python assertions enabled. We used
Python 3.12.2, NumPy 2.4.2 and Rust 1.98.0 on macOS. Keep the earlier
USE, PERSIST, IV and III materials and both championship tags. Work is
local and CPU only. The existing macOS guard uses nice 17, single-thread
limits and pressure monitoring. Run sequentially. No service or external
opponent is needed.

## Verify or regenerate

```sh
set -e
s=search-study/continuity
guard=search-study/iii/guard.py
(cd "$s" && shasum -a 256 -c SHA256SUMS)
python3 "$guard" python3 "$s/assemble.py" base
for step in experience train forecast tournament repeat connect diagnose convert explain contributions intervene isolation routes same checks
do
    python3 "$guard" python3 "$s/$step.py"
done
for batch in matches strong
do
    python3 "$guard" python3 "$s/fresh.py" "$batch"
done
export RAYON_NUM_THREADS=1
ruff check "$s"
ruff format --check "$s"
rustfmt --edition 2021 --check "$s/engine.rs" "$s/extras/connect.rs"
clippy-driver --edition 2021 --emit metadata -Dwarnings -A clippy::manual_isolate_lowest_one work/continuity/port/main.rs -o work/continuity/check.rmeta
```

The port generator checks the frozen Championship II tree. Only scratch
copies are compiled. The final driver is work/continuity/next. Learning
and diagnosis use different commands. The exact command accepts positions
only in the last eight empties. The Othello training data generator uses
the ported rollout player with proof disabled. Existing matches, solver
responses and self-play transcripts are cached. Calculated tables, fitted
parameters and replayed paths are compared with the archive. Checks
include restoring the order of passes, replaying two openings for each
arm, seat and fitted history in both panels and checking that zeroed
memory recovers the stateless score. The portable policy implementation
independently checks sampled moves. Qualification scripts replay the
legality and final score of every game.

For a full regeneration use a separate disposable checkout. Move the copy
of this study's results aside and make a fresh empty results directory.
Build the existing championship libraries locally if needed, then run

```sh
set -e
s=search-study/continuity
guard=search-study/iii/guard.py
python3 "$guard" cargo build --manifest-path championship2/Cargo.toml --release --offline --locked
python3 "$guard" python3 "$s/assemble.py" base
for step in experience train forecast tournament repeat connect diagnose convert explain contributions intervene isolation
do
    python3 "$guard" python3 "$s/$step.py" run
done
for batch in matches strong
do
    python3 "$guard" python3 "$s/fresh.py" "$batch" run
done
for step in routes same checks
do
    python3 "$guard" python3 "$s/$step.py"
done
(cd "$s" && shasum -a 256 -c SHA256SUMS)
```

Use a single release build in championship2/target. The secondary C4
adapter expects one matching knotrail_zero rlib and the zero_iii rlib.
Full reproducibility of floating-point coefficients and compressed
bytes depends on platform and library versions. Use the archived fits
for cross-platform scoring checks.

## Evidence map

* teach-K.gz records game, number of placements, bitboards of the mover
  and opponent and action/visit pairs in legal order. The sample sort in
  the original learner can put a pass after the position that follows it.
  Sort passes first at equal occupation. The next board reconstructs the
  actual move for the history update. No future board is an input feature.
  The last action has no subsequent use. Training targets are visit counts
  divided by 511. There are 512 simulations including the root expansion.
* fit-K.json stores both current-board adjustments, two historical
  adjustments and the gate. plan-K.json holds a separate forecast and
  readout. The exact feature order is in learn.py and forecast.py.
* matches-K.gz and strong-K.gz rows give opening ID, arm, seat, twice
  the points, full path as hexadecimal bytes, decision count, gate
  approvals, changes relative to board-only and differences between
  short and accumulated traces. Arm numbers are 0 parent, 1 board, 2
  carry, 3 slow, 4 gated, 5 release and 6 forecast. One byte per move,
  A1 is zero, 40 hex is pass. The strong rows also count choices from
  older forecasts and choices that bypassed a live top forecast. In arm
  6 approvals mean a positive forecast and positive applied adjustment
  on the chosen move, and the long field counts updates retaining any
  older prediction. Other arms have zero for the last two fields.
* wdl-K.gz and the two panel-specific variants list action/value pairs
  for the sorted unique boards reconstructed from each transcript. Values
  are from the mover's perspective. Only diagnostic readers open them.
  Archived counts in games.csv refer to the USE panel. The two new
  panels have their own cases, rates and cross-scored route tables.
* The 6077 position and prefix come from ../use/results/swings.json.
  lines.csv uses disc margin under the worst legal opponent reply and
  worst own tie. A positive margin means a guarantee. attribution.csv
  uses zero-based source indices. occlusion.csv is a retrospective
  analysis of the original history 1 scorer. No modified weights are
  produced. The random four-empty paths in roots.json are decimal
  action numbers with −1 for pass.
* connect-K.gz contains game number, ply, observed action and eight
  numbers per legal column (column, visits and six current signals).
  The held-out transfer table averages decisions within each game.
