# SEARCH · When thinking changes a good decision

This study starts at [Championship II](../results/championship2/README.md).
It keeps both championship players and their evidence frozen. Nothing here
enters the published players. The [release record](references.md) identifies both immutable commit IDs. The [protocol](protocol.md) records the planned
comparison and the later correction to timing.

The [follow-up study](iii/README.md) covers adaptive search, plain UCT
controls, the native ARENA comparison and transfer to Othello.

## What search changed

At 100 simulations Championship II Guided rescued 247 of Direct's 732 errors
and overturned 91 of its 5,973 correct decisions. The net improvement was 156.
At 1,000, the net improvement was 283, even though search still overturned 96
correct decisions. A correct move preserves the best achievable outcome class
under perfect play. Any equally good move counts.

| Simulations | Both correct | Search rescued | Search overturned | Both wrong | Guided accuracy |
|---:|---:|---:|---:|---:|---:|
| 1 | 5,973 | 0 | 0 | 732 | 89.08% |
| 10 | 5,876 | 105 | 97 | 627 | 89.20% |
| 30 | 5,884 | 172 | 89 | 560 | 90.32% |
| 100 | 5,882 | 247 | 91 | 485 | 91.41% |
| 1,000 | 5,877 | 379 | 96 | 353 | 93.30% |

The first simulation only expands the root. Championship II then falls back
to Direct. Across the [same 6,705 positions](data/paired.csv), increasing
search from 100 to 1,000 corrected 209 decisions and spoiled 82. Most of
the reversals happened early.

| Stones already played | Boards | Corrected | Spoiled | Net |
|---|---:|---:|---:|---:|
| 0–11 | 1,839 | 64 | 53 | +11 |
| 12–25 | 2,800 | 99 | 27 | +72 |
| 26–41 | 2,066 | 46 | 2 | +44 |

On 39 positions Direct was right and both 100 and 1,000 simulations were
wrong. [The 148 individual cases](data/reversals.csv) include every position
where either budget spoiled Direct's decision. [The phase table](data/phase.csv)
separates reversals from wins all the way to losses. These are diagnostics
on a familiar solver panel. The positions can be correlated.

### A decision to replay

Play columns **2, 1, 4** from the left. On this board, column 4 is the only
winning choice. The [visit trace](data/trace.csv) uses zero-based columns, so
this is row 201 of the assessment file, line `103`, action 3. The centre has
54 of the 99 child visits after 100 simulations. The leader changes to column
3 at simulation 282, and that losing move has 603 visits at 1,000. The centre
retakes the lead at 8,338. The policy applied throughout the tree picks the
centre at 1,000, with 757 visits. The same switch occurs on the reflected
board reached through `365`. The two cases illustrate one failure, not
independent replications.

## Fixed work

Each row uses the same boards. Only 001 uses the original Direct baseline.
For the other arms Direct stays frozen at 89.08%. The final column measures
process CPU per initial decision on the 128 six-ply clock starts in a separate
batch of 1,000 simulations per board. It includes loading once per batch,
prefix reporting and process I/O. It measures this implementation on a shared
Mac. The cost ratios are indicative.

| Arm | Policy and value | 100 simulations | 1,000 simulations | ms per board |
|---|---|---:|---:|---:|
| 001 | Championship I Guided | 90.69% | 93.12% | 11.85 |
| 002 | Championship II Guided, root only | 91.41% | 93.30% | 11.62 |
| 003 | Policy at every ordered node | 91.62% | 93.23% | 32.93 |
| 004 | Policy through depth two | 91.72% | 93.17% | 12.66 |
| 005 | Root only and new evaluation | 91.41% | 93.26% | 249.35 |
| 006 | Full tree and new evaluation | 91.75% | 93.32% | 247.59 |
| 007 | Root plus uncertain nodes | 91.56% | 93.04% | 27.72 |

The depth-two policy corrected 70 of the root-only player's errors at 100
simulations and introduced 49. The full combination corrected 90 and introduced
67. At 1,000 the full combination finished one decision ahead of root-only,
with 67 repairs and 66 losses. There is little evidence here for choosing the
most expensive model. The other policies can still solve different positions.

The learned evaluation is deliberately small. It fits ten coefficients by
ridge regression on 90,856 nonterminal positions from 4,096 games. Features
include the original value, occupancy, the top Direct score, score gap, fraction
of eligible columns and interactions. Targets are realised results from the
side to move. Computing the features runs the Direct scorer for each nonterminal
child examined during expansion. Even ten coefficients can be expensive.
This tests one form of value calibration. It leaves open how well a new
independently learned whole-board evaluator could perform.

## SEARCH-008 · CPU time against ARENA

**Keep Championship II root-only as the reference.** The predeclared
100 ms comparison gave full-tree mixing a difference of −3.91 percentage
points against root-only. The paired 95% interval runs from −7.92 to +0.10.
There is no demonstrated improvement or conclusive regression. Through-depth-two
mixing at 25 ms is the most useful lead to replicate.

| CPU per move | Zero arm | Score | Change vs root, pp | Paired 95% interval for change | Median simulations |
|---|---|---:|---:|---:|---:|
| 25 ms | Root | 47.27% | — | — | 5,799.5 |
| 25 ms | All | 47.85% | +0.59 | −3.85 to +5.02 | 1,303 |
| 25 ms | Depth two | 50.98% | +3.71 | −0.54 to +7.96 | 5,624 |
| 100 ms | Root | 50.98% | — | — | 46,864 |
| 100 ms | All | 47.07% | −3.91 | −7.92 to +0.10 | 19,815 |
| 100 ms | Depth two | 50.59% | −0.39 | −3.65 to +2.87 | 47,663 |

[Corrected scores and timings](data/scores.csv) use a common clock path,
including tree destruction. Every row covers 128 six-ply starts, each played
both ways against the frozen ARENA Education network in the original local
search implementation. The independent grid referee checked all 1,536 games
and the initial 1,536 records. The per-seat clock carries overrun. Mean CPU
per decision was within four microseconds of the requested budget on both sides.
ARENA's clock retains its original treatment of Python object release.
Simulation counts include repeated terminal visits. A higher count need not
mean the same increase in unique positions. The intervals use 1.96 standard
errors of the 128 paired opening scores and describe variation across starts,
conditional on this shared Mac and these players. Other comparisons are
exploratory. No clock or policy was tuned using these games.

The [first run](data/initial/scores.csv) charged tree release only to the
frozen root reference and also used a separate native path for that player.
It suggested a larger full-tree penalty of −5.47 points at 100 ms. The
corrected interval includes zero, so the apparent certainty did not survive.
The same openings were reused. The size of the shift cannot be attributed
to timing bookkeeping alone. Do not pool the runs.

All 128 boards are distinct up to reflection and move order and exclude both
clock championships and the reserved confirmation set. A later audit found
56 overlaps with earlier diagnostic and experimental panels. On the
[remaining 72](data/sensitivity.csv), the primary difference was −5.21 points
(−11.02 to +0.60), and the 25 ms depth-two difference was +3.47 points
(−2.60 to +9.55). No claim of disjointness from every training position.
In that CSV the CPU totals are for the full run and scores use the subset.

**Next test.** Predeclare depth two against root-only at 25 ms on a larger,
independent panel excluding all those earlier studies. Measure unique nodes
and policy calls alongside visits. Keep the 256 reserved openings untouched.
Neither parity at 25 ms nor a change in the crossover has been established.

## Reproduction

Run from the private Zero root on macOS. Use a fresh checkout for reruns.
Python 3.12, NumPy, CPU PyTorch and the external assets described in
[the crossover study](../results/crossover/README.md) are needed. The solver
answer file is checked by digest. Only the reserve exclusion routine reads
position metadata during sampling. Neither solver labels nor the ARENA weights
enter the autonomous fit. The solver panel is read only for assessment and
the external network only plays as the opponent.

```sh
mkdir -p work/search work/search-aligned
cargo build --manifest-path search-study/Cargo.toml --locked --release -j 2
python3 search-study/prepare.py
python3 search-study/exam.py
python3 search-study/cost.py
python3 search-study/matches.py
python3 search-study/transitions.py
python3 search-study/check.py
cargo test --release --manifest-path search-study/Cargo.toml
cargo test --release --manifest-path search-study/Cargo.toml trace -- --ignored
```

For an audit of stored decisions and matches, run the following commands.
The CSV outputs are regenerated. Keep the frozen records alongside them.

```sh
python3 search-study/exam.py audit
python3 search-study/matches.py audit
python3 search-study/transitions.py
python3 search-study/check.py
shasum -a 256 -c search-study/SHA256SUMS
```

Each line of moves-N.txt holds III Direct for identity checking followed by the
five search prefixes in ascending order. Arm 001 uses the recorded Championship I
Direct moves for its comparison. The build instruments a local copy of the
frozen search source. Reference 100-simulation decisions agree on every board,
and a separate test checks exact visits and rewards across five budgets.
Clock transcripts follow the championship format. Opening pairs are resumable
in work/search-aligned. Use a new directory for an independent clock run.

[THINK follow-up](THINK.md) · Exact replay of the two switches and a retrospective study of when to continue searching.
