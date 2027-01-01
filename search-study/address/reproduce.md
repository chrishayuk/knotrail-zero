# Reproduce ADDRESS

Run in Bash from the repository root with assertions enabled. Keep the
earlier study trees, port dependencies and championship tags. We used
macOS, Python 3.12, NumPy 2.4 and the installed Rust toolchain. No GPU,
network, native championship process or external opponent is required.
Use the same numerical environment for byte comparisons.

```sh
set -e
s=search-study/address
(cd "$s" && shasum -a 256 -c SHA256SUMS)
run_address() {
  python3 search-study/iii/guard.py python3 "$s/$1.py" "${@:2}"
}
run_address compile_address base
run_address check_maps
run_address acquire
run_address competition audit
run_address lazy
for panel in random league
do
  run_address populations "$panel"
  run_address diagnostic "$panel"
  run_address opportunity "$panel"
  run_address trace_address "$panel"
  run_address navigation "$panel"
  run_address demonstration "$panel"
done
run_address validation
run_address validation cpu
export RAYON_NUM_THREADS=1
ruff check "$s"
ruff format --check "$s"
rustfmt --edition 2021 --check "$s/address.rs"
clippy-driver --edition 2021 --emit metadata -Dwarnings -A clippy::manual_isolate_lowest_one work/address/port/main.rs -o work/address/check.rmeta
```

Run sequentially. The existing Mac guard sets nice 17 and limits library
threads. It yields under pressure. Scratch builds use work/address.
Competition checks every recorded trajectory and score. The audit option
regenerates 216 games. Add regen to reconstruct the starting boards.
For an independent regeneration in a separate checkout, begin with an
empty address/results directory, retain the JUDGEMENT self-play files,
skip the initial checksum check and run competition with run and audit.
Verify the checksums at the end. Saved files are immutable. Existing
transcripts and solver results are reused if present. Timings print to
stdout.

## Direct execution

After compilation, a Python example from the repository root is below.
Bits run from A1 to H8 in row-major order. Inputs are mover, opponent,
then readout index. Pass handling belongs to the game adapter.

```python
import sys
sys.path.insert(0, "search-study/address")
from lazy import direct
moves, scores, probes = direct(1, (34628173824, 68853694464), 5)
print(moves[scores == scores.max()], probes)
```

The names list in fetch.py includes the frozen control as index 0.
The six learned models occupy indices 1–6. Their binary operation ids
start at 0. Each file contains 24 eight-byte instructions followed by
24 little-endian double coefficients. Each instruction specifies the
operation, local gate, locator, payload test, direction, relative offset,
pool and reserved byte. Only the fields needed for that operation are
used. Term ids follow file order across the three base and persistence
consumer policies. See instructions.csv for explicit identities.
All model loaders check operation ids. The invalid pilot at 3d15d68
is excluded. 0343605 is the valid model freeze.

The on-demand reader executes only the requested additional tests and
caches by term and square. The base scores still use the previous player.
The dense competitive path instead computes every activation map once,
including the persistence mask, and evaluates every addressing branch
before indexing its result. This forces a common execution schedule.
The loop consumes one matched bit per step and stops after success or
an empty set. No predicted move or board transition is searched.

## Training and evaluation

* Three independent streams of 192 archived UCT 512 self-play games.
  Targets are the 511 child visits divided by 511. Excluding forced moves,
  passes and the last four empties leaves 31,947 boards.
* Seeds 680010–12 shuffle rows. Seeds 680110–12 generate paired rule
  proposals. Each family gets the same 3,840 candidate budget. We rank
  by absolute visit residual divided by damped scale on 384 boards,
  then use 192 candidates for 24 full-stream coordinate updates.
  001 keeps one rule per bucket. Arithmetic means within buckets are
  rounded to the nearest 1/64. A local gate multiplies the result.
  No particular Othello square or tactic is in the proposal generator.
* The first 96 openings are 16 uniform placements. The other 96 start
  with six uniform placements followed by 18 UCT 30 placements. The
  competition uses UCT 100 with shared opponent and tie seeds. Game files
  contain opening id, arm, seat, doubled points and hex path. Byte 64 is
  pass. Opening ids begin at 8000. Each shard is independently cached.
* Random trajectories use fresh seed 681704, continuing uniform play
  to termination. League trajectories come only from the frozen reference
  in the new matches. Ordinary boards include both sides. Identical
  oriented bitboards are deduplicated within panel. Matching training
  boards at five to eight empties are excluded up to symmetry.
* Stress families start with nine empty cells. We permute the next
  seven placements without passes. Require at least two possible final
  boards with both remaining moves legal. Exclude the symmetry class
  of the 6077 empty-square pair. Earlier variants with the same final
  board take precedence. Each row records bitboards, source game id,
  prefix length and hex suffix. Validation independently checks every
  suffix and its exact outcomes.
* The exact command is confined to diagnosis. Its value is win, draw or
  loss with both players optimal. The intervention demonstrations
  separately compute worst disc margin with the actual player continuing.
  Diagnostic ties use first action, games use paired random ties, proofs
  require winning under the worst tie. All examples are retrospective.
* Capacity is measured by adding the specified features to the full
  frozen observation. For each exact input group, subtract the largest
  number of boards sharing one optimal action from group size.
  Different signals need not yield different decisions. The two-action
  margin diagnostic groups on differences between action responses.
  All-proposal results are unbudgeted diagnostic ceilings. Random
  comparisons average 160 consecutive blocks of 24 from the candidate bank.
* Navigation fixes each matched destination to its training mode for
  that instruction and candidate. Ties choose the lowest index.
  Unmatched queries do nothing. A key with no successful training
  location keeps its actual read. A separate adjacent-hit control keeps
  the hit indicator but reads the immediate neighbour. Neither is involved
  in model selection.

## Resource checks

The independent reader matched all top sets and scores within 1e-12
across 32 starting boards, three histories and nine configurations.
The test harness checked 1,609,344 translated flags and 72,240 instruction
responses. All 34,939 stress positions were independently replayed.

On this Mac the dense shared path took a median 292 microseconds per
board, including process and data transfer costs. The additional scan
across 192-board batches measured 67.25, 64.76, 66.21, 67.64, 69.25 and
66.09 microseconds per board for the six readouts in order. These are
CPU observations from batched research execution. The sparse reader used
about 304 additional distinct term and location pairs per starting board
for 004 versus 661 for 002. Those probe counts exclude the common offset
and do not account for unequal predicate costs. See results/lazy.csv.
