# Foundation qualification results

The migration preserves the six competitive decision fixtures. Learn coordinates real discovery interventions, reopens historical commits and measures private consequences. The new shared consumer completed ten proposals per game with exact continuation. Its downstream results give no basis for a competitive replacement.

## Frozen competitive profiles

| Profile | Connect Four, Championship II | Othello, fixed UCT 100 pilot |
|---|---|---|
| Direct | 89.08% optimal, 76.04% vs MCTS 100 | VALUE fit 1, 89 wins / 4 draws / 35 losses, **71.09%** [63.95, 78.24] |
| Guided | 91.41% optimal, 80.73% vs MCTS 100 | Fit 0 root, 107 / 3 / 18, **84.77%** [78.31, 91.22] |
| Champion | 90.20% optimal, 77.34% vs MCTS 100 | Fit 0 root and leaf blend, 109 / 1 / 18, **85.55%** [79.08, 92.02] |

Connect Four measurements come from [Championship II](../results/championship2/README.md). Its solver panel had 6,705 positions and ladder used 192 pairs per rung. We repeated decision checks only. Direct uses the autonomous DISCOVER compact scorer, learned filter and distinct-cell rule. Guided and Champion mix it into the root at 50% and 25%, retaining the respective [Championship I](../results/championship/README.md) interiors. Guided inherits reflected repair seed 3 and consolidated window 6 seed 101. Champion uses the reflected seed 101 checkpoint for both. Historical executable and evidence identities remain fixed.

Othello comes from a separate local regression panel. Random legal openings from Python seed 918440 alternate 8 and 16 placements, with no early passes. Each of 64 distinct starts is played twice per role with the seats exchanged. Both sides use input seed 918440 plus the opening index. Direct has no search. Guided and Champion use 100 simulations with 55% prior mass on the proposal and 45% uniform. Champion also blends 60% rollout and 40% learned signed-occupancy evaluation. The UCT policy uses the same search engine without prior or leaf guidance. All receive the same per-opening seed schedule. Scores count a draw as half. Intervals use the 64 opening-pair means and a two-sided 95% Student t approximation. They do not measure training-history variation.

The [paired comparison](results/qualification.json) uses Learn on one two-seat observation per opening. Champion minus Guided was +0.78 pp [−6.93, +8.49] against the same opponent. This is inconclusive. The matches do not distinguish a human skill level or a definitive champion. There was no new Edax, neural, clock or championship tournament.

Othello Direct consumes all three IV generation 4 observation streams, seeds 671104–671106, their learned persistence consumers, CONTINUITY interactions and the VALUE mixed local judge. Each role selects a particular fit. The catalogue is CONSUME 0-chain-512. The leaf evaluation weights for search come from TWIN leaf.txt, fitted to autonomous games. The [native builder](othello/build.py) reconstructs and hashes model contents. It does not copy an unpublished website bundle. The game adapter and inference equations use the frozen implementation. The TWIN hooks are currently source substitutions guarded by exact matches and decision fixtures. A typed hook is a remaining maintenance task.

## Preservation and performance

* The old and migrated C4 executables agreed on all 512 decisions per role. The frozen and independently rebuilt WASM each matched 515 positions for each of three roles plus filter, 2,060 comparisons per build. This was fixed-work Node WASM execution. The shipped 536,868-byte binary was left intact. The scratch build was 537,199 bytes (+331).
* The private Othello WASM rebuilt identically, 200,285 bytes. Its decisions and simulation counts matched the earlier native and rebuilt native executors on 18,158 moves, including UCT. The standalone public-input runner independently matched the moves, 384 forced passes and 384 terminals. The two web and native checks refer to the same game trajectories. No visitor interface or deployment was changed.
* [CPU measurements](results/cost.json) are local observations under concurrent load. Median of five alternating runs, mean process microseconds per move on the C4 panel, old to migrated, was 24.01 to 24.18 Direct, 629.90 to 606.55 Guided and 625.16 to 618.96 Champion. Executables grew from 982,688 to 984,688 bytes. The private Othello native binary was 492,784 bytes in both builds. The separate public-input runner was 475,808 bytes. The replay CPU fields include UCT, protocol and all moves by both sides. These samples support no throughput claim.
* [VI comparison](results/vi-cost.json) used five alternating runs of two identical continuation blocks. The native output traces matched byte for byte. Median process CPU rose from 114.87 to 116.51 ms. Conversion is excluded from timing. Including pack files, the closed start grew from 516,096 to 537,512 bytes and the continued state from 2,011,136 to 2,048,936 bytes. Keep the complete directory. The two-byte directory entry is a reference into existing machinery.
* The new research repositories after ten proposals occupied 11,608,064 bytes for Connect Four and 11,685,888 for Othello, including private revisions and embedded evidence before permission tests. A local debug run with two histories, cold restart, historical reads and intervention checks took approximately 20 seconds. There was no earlier equivalent for this workflow. Assess storage growth before longer runs.

## Historical restoration

[Ordered receipts](results/history.json) preserve these checks.

1. **VI, history 0.** Core converted four independent copies. Learn compare withheld only the (3,16) priority offer. Ordinary screening remained available. Both starting score digests and pins matched. The real executable checked the index intervention before any teaching step. Both paths reproduced two blocks of 64 screened candidates, eight offers and three trial rates per block. Offers, selected terms, scores and held-out hit totals matched the archived K1 and A traces. Both cold replays matched. Final private hits were 209 and 208. This fixture tests deterministic lineage, without estimating population-wide competitive benefit.
2. **VIII, history 9, root 296.** Learn reopened the converted commits. Native evaluation reproduced 42 candidate scores over 22 states on each path. The refit lost the guarantee. Complete restoration and restarting before assignment with three replayed blocks reproduced the original pin and scores. The independent continuation verifier checked every reply. Parent 4218 has zero weight and gates child 1228. The child-disable and late-attachment examples remain recorded controls.
3. **XIII, Connect Four.** Learn rescored the recorded frozen judge by ordered ID. Among 16,384 ordinary endgames it gained 36 guarantees and lost 12. Among 2,048 disagreements 40 improved and 11 deteriorated. The 8,192 paired openings yielded 51.08%. These are rechecked historical outcomes. They were never supplied to the new learner.

## Ten shared acquisition opportunities

One fixed history per game. Each stream contains 768 previously archived XII disagreement positions, disjoint by board identity. The first supplied candidate discovery, the second supplied reusable private qualification, and the third was read only after the ten proposals were frozen. The [protocol amendment](PROTOCOL.md) records a failed quartile proposer before the final 31-cut experiment. These panels were used in prior research. They are migration fixtures with no claim of fresh independent replication.

Features are 15 archived observations rounded to millionths. Rust searches an ordered set of thresholds, both directions and both actions, optionally conjoined with an eligible acquired parent. The default retains the incumbent. The most recent matching authorised rule wins. Each score compares challenger and incumbent continuations. Two policy pairs receive half the weight and four random pairs share the rest. Signed outcomes −1, 0 and +1 are transformed to game points. The integer numerator is 16 times a per-position point difference. Zero proposes by positive training gain. Learn measures coverage and gross changes. Zero accepts a positive private net with complete coverage. Retained evidence and execution are independent of discovery permission.

| Game | Examined | Accepted proposal indices | Improved / worse / same on stream 2 | Gross gain / loss in units | Mean paired change |
|---|---:|---|---|---:|---:|
| Connect Four | 29,787 | 2, 4 | 57 / 63 / 648 | 270 / 313 | −0.35 pp |
| Othello | 48,943 | 0, 1, 3, 5, 9 | 239 / 201 / 328 | 956 / 735 | +1.80 pp |

These measure archived continuation points on disagreements. They cannot be interpreted as complete-game win rates. Each private panel was reused. The [full trajectory](results/cycle.json) includes trial and decision pins, parent identities, gross effects, rejections and final per-rule scoring removals. Each step ran in a new process. A copy made after five steps reproduced steps 6–10 exactly. Both games recovered the original decision digest on permission restoration. The independent Python evaluator checked all archived observation vectors on the held-out panel.

**Inspectable failure.** In [the acquisition notebook](Acquisition.ipynb), disabling only Othello parent 3's discovery permission preserved all current decisions. The next trial changed from a feature 14 child of 3 to an unparented feature 8 predicate. The child passed private admission by four units but lost eight units downstream. Withdrawing parent 3's vote after that acquisition changed the net from 213 to 190 units while retaining the child. These interventions demonstrate separable permissions. They also expose why private admission remains insufficient for competitive promotion.

## Verification boundaries

The original suite passed before migration. The final root suite passed 136 tests, Championship II six, native Arena bridge six and search-study eight. The two existing ignored research generators remained skipped. Rust formatting, root Clippy with warnings denied and both notebooks passed. No tags moved. The only changes under championship2, arena and search-study were dependency locks. No model files, stored experiments, site files, external repositories or championship measurements were changed.
