# SYMMETRY 009–016 · What changes when a score is shared?

**Equal score sharing replicated. Consistent orientation fixed reflection failures but added little to total capability.** Retain A+B as the reference. No new player met the joint acquisition, preservation, transfer and playing targets.

## Independent examination

Four fresh panels of 600 boards each, repeated for six histories. The mask excluded 7,215,291 canonical positions including the new self-play roots. Game points here use a separate single opponent key, 28,812 games per player. The three-stream ladder is below.

| Player | Guarantees | Kept of 629 A+B | Gains / losses | Also won reflected | MCTS 100 |
|---|---:|---:|---:|---:|---:|
| A+B | 629 | 629 | 0 / 0 | 230 | 39.59% |
| 10% | 747 | 585 | 162 / 44 | 352 | 41.77% |
| 25% | 902 | 541 | 361 / 88 | 516 | 44.92% |
| 50% shared | 1,011 | 452 | 559 / 177 | 846 | 46.47% |
| Per-template | 725 | 321 | 404 / 308 | 334 | 34.82% |
| Adaptive rate | 880 | 447 | 433 / 182 | 679 | 45.58% |
| Route each move | 883 | 445 | 438 / 184 | 699 | 45.69% |
| Hold chosen policy | 990 | 460 | 530 / 169 | 807 | 46.19% |
| Canonical each move | 987 | 443 | 544 / 186 | 987 | 46.48% |
| Fixed frame | 1,022 | 453 | 569 / 176 | 1,022 | 46.69% |

Shared gained 382 over A+B, with positive changes in all six histories and all four panels. Its paired 95% board bootstrap interval was +315 to +445. The primary comparison of fixed frame with shared gained 11, interval −9 to +33, with panel changes +8, −1, +1 and +3. The intervals resample boards within each panel 4,000 times, keeping all six histories paired. They do not measure uncertainty across new training histories.

Frame recovered 12 of the 177 wins exclusive to A+B and added 53 outside the A+B/shared union. Of those 53, 36 were present in the local historical inventory and 17 were absent from its 896 configurations. Absence from that inventory cannot establish novelty across all prior experiments. Frame lost 54 shared wins. The fresh results illustrate why reflection consistency and preservation of original capabilities need separate tests.

On the spent panels, frame achieved 1,149/1,149 on reflection but retained only 560/735 A+B wins. Its 22 recoveries of A+B-only wins came with 78 shared losses. The 10% arm recovered 142 of 179 but gave up 461 shared wins. None of the learned gates beat equal sharing on either population.

## Prospective self-play pilot

Six matched pairs started from empty policies. Each received 100 generations of 128 new MCTS-64 lessons, with 128 replay lessons after generation one. Both grew to 104 stored terms through the same schedule. For each term the control uses two identical half-weight copies. The tied arm uses a reflected second copy. The two weights are summed after each fitting pass and re-expanded from one stored coefficient. Paired terms are temporary. This matches sample and search counts, not wall time. These small players use no historical specialist weights.

| Training | Deployment | Fresh guarantees | MCTS 100 |
|---|---|---:|---:|
| Ordinary | Ordinary | 186 | 14.31% |
| Ordinary | Pooled | 243 | 16.99% |
| Tied | Pooled | 192 | 19.23% |
| Tied | One orientation | 140 | 13.36% |

Training with sharing scored higher than deployment-only pooling in five histories, including one by just half a game point. Yet it lost 51 net guarantees relative to deployment-only pooling, with changes of −12, −16, −3 and −20 across panels and a paired 95% interval of −89 to −13. The effect on strategic completion argues against replacing the deployment-only control. This small pilot does not establish how a full historical specialist bank would train.

## Reconstructing the original result

The unit is a history–position pair. Each of six histories plays the same 2,400 positions in each population. A guarantee requires beating every legal defence, checked with two traversal orders. A+B is the frozen reference. Shared averages each of five specialists’ raw column scores with the corresponding scores on the reflected board, then applies the existing selector. This changes neither the specialist weights nor the search budget of zero.

On the four previously examined panels, A+B won 735, shared won 1,124 and both won 556. Choosing a whole policy in hindsight yields 1,303. Allow the choice again at each decision, carrying forward the selected controller and requiring success against every opponent reply, and the diagnostic ceiling rises to **1,711**. The oracle searches during diagnosis. Its extra 408 wins are unavailable as training labels.

### Where the 321 wins came from

A+B failed on both orientations in 321 of shared’s 568 additions. Follow one deterministic refutation of A+B until its chosen column differs from the winning policy’s. Align the incoming controller for the proposal comparison.

* The first differing column was at the root in 97 cases. In 224 it came later.
* The winning column was absent from the original offers in 180 cases. In 141 the routing system already had access to it.
* Among pooled specialists picking that column, 140 cases had native support, 300 had a specialist that switched to its reflected favourite, and 37 had a specialist picking neither of its individual favourites. These overlap. In nine cases only the third mechanism supported the column. These observations identify changes in rank. They do not identify which signed contributions caused the change.
* Replacing the first differing decision, including its outgoing controller, restored 74 guarantees. Allowing one change anywhere on that refutation restored 82 using the winning policy at the actual incoming controller. A single change elsewhere would leave this refutation intact. The other 239 need multiple such edits. This bound applies to individual decision overrides. One reusable rule could affect many decisions.

For the **179 losses**, the first divergence occurred at the root 78 times. The old column was unavailable in 107 cases with aligned controllers. Reinstating one A+B decision restored 75 complete strategies. Of the two imperfect players, neither subsumes the other.

### Same move, different future

Among the 138 shared wins that failed on reflection, the five specialist proposals agreed in all 138 at the first divergent column after controller alignment. Keeping the bad orientation and supplying the good incoming controller matched the good column in four cases. In the other 134 cases even that failed. The entry selector differed in 132 aligned comparisons. These counts describe the first divergence on one refutation per pair.

In two cases, changing **only the source passed to the next turn** while keeping the move restored the entire win. Run `cargo test --release --bin zero equal_move_different_controller_changes_the_guarantee` to reproduce history 1, zero-based index 1912. Both policies make the same first move. Passing controller 0 instead of 1 at the root suffices. The player follows the previously losing policy everywhere else. The added test uses a spent case and made no change to the qualification logic.

## Opponent ladder

Three new opponent streams, six histories and 2,401 four-ply sequences with colours reversed give 86,436 games per cell. Points include half a draw. Histories share openings, and different sequences can transpose.

| MCTS simulations | A+B | Shared |
|---:|---:|---:|
| 30 | 66.08% | 71.15% |
| 50 | 56.95% | 62.53% |
| 100 | 40.33% | 46.82% |
| 300 | 24.09% | 30.34% |
| 1,000 | 17.54% | 22.75% |

## Training and controls

The [protocol](protocol.md) and frozen executable inputs precede the new panel draws. The scoring arms use original A+B at zero and ratios 9:1, 3:1 and 1:1 at 10%, 25% and 50%. Positive sharing uses a reflection-consistent tie order. Canonical resets the frame each turn. Frame chooses once from the initial board and holds it, including across controller resets. None of the four fresh panels contains a self-reflecting root.

The adaptive and binary gates learn from 9,216 self-play roots from ply 22 onward. Each history contributes 768 per student after canonical deduplication within the history. Exhaustive replies test the policies directly with game rules only. The table indexes how many specialists support each entry selector’s move under native and equal sharing. A change needs two more complete wins in its cell than equal sharing. Adaptive selects among all four rates. Route selects either endpoint. Hold makes the binary choice once at the root. This is a small conditional table trained on whole-policy outcomes, so using it every turn is an extrapolation.

The template arm measures the direction of change in log likelihood of search visits at 25% sharing. It disables sharing when both students’ logs give a negative derivative. Of 2,111 slots, 1,567 remain shared. No solver answers, examination positions or historical failure traces enter these fits. Logs come from separate student policies, with matched random keys between the two training conditions.

## Implementation and evidence

A separate cost test reused the native scores already computed inside the shared dictionary, adding reflected scores just before ranking. It left the original selector terms and their tie rules unchanged. It agreed on every routing address, five proposals and five actions including source IDs over 2,400 spent boards × two orientations × six incoming controllers × six histories. In an alternating-order microbenchmark, mean CPU time fell from 14.04 to 11.14 µs per options call, a 20.7% reduction. This post-freeze check does not measure end-to-end playing speed.

A separate [role permutation control](../../scripts/equivalence-roles.py) let both players use different column permutations. It factors 5,040² pairs into a common map and a relative map. Full legal-action masks eliminate incompatible relative maps before replaying terminal signals. The first observed game in this stream left only the identity relative map. After 256 games, the common identity and common reflection survived and both passed 4,096 more games. The class and rules were supplied. This test discovered no further transformation.

* [Summary](summary.txt) gives paired differences, individual histories, timing, wins, losses and reflection. The `exam-*` and `spent-*` ledgers use the bit order in each methods file. `cases-*` index the original positions from zero. `oracle-*` hold the ceiling counts.
* `python3 scripts/equivalence-audit.py results/equivalence` checks the frozen manifests and recomputes the summary. Later source versions are matched to the exact archived files in `previous/`. The post-freeze changes are the witness regression test and the cost comparison.
* `scripts/equivalence.sh` regenerates the study in new directories with the recorded keys. It requires the prior SYMMETRY scratch files and the same historical model directories used by ACCUMULATE. It compares deterministic outputs separately from CPU timing. Use `--diagnostics-only` to stop before the full panel and game replay. All examined keys are now spent.
