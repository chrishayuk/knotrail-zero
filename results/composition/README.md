# How much search can a learned Connect Four policy replace?

One selected policy scored **52.14% against 100 simulations per move** across five new match seeds. Ten generations later the same training run scored **49.11%**. Across three training seeds, beating 100 consistently and retaining tactical skills remains an open goal.

The three experiments below use the same mixed-start runs in different ways. The first tests the original policies. The second replays their experience to compare representations. The third trains fresh students from conventional search visits.

## 1. Original players with search switched off

Zero chooses the legal move with the highest learned score on the current board. Ties go to the first such move. It evaluates no successor, checks no candidate for an immediate win and runs no simulations. The opponent uses conventional Monte Carlo tree search (MCTS) with random rollouts. A draw earns half a point.

![Direct policy scores across conventional search budgets](search-free.svg)

[4K chart for video](search-free-4k.png) · [Generation 15 games](all-openings-15.txt) · [Selected generation 5 games](all-openings-5.txt)

Each cell uses every four-move opening sequence, played in both colours, for 4,802 games. Different sequences can reach the same board. The last column is a checkpoint chosen for its earlier score against 30 simulations. It is excluded from the three-seed mean.

| Opponent simulations | Seed 1, gen 15 | Seed 2, gen 15 | Seed 3, gen 15 | Gen 15 mean | Seed 3, gen 5 |
|---:|---:|---:|---:|---:|---:|
| 30 | 54.56% | 65.82% | 73.43% | **64.60%** | 76.88% |
| 50 | 45.50% | 55.99% | 64.74% | **55.41%** | 69.61% |
| 100 | 30.27% | 40.88% | 50.23% | **40.46%** | 52.08% |
| 300 | 18.08% | 27.12% | 32.44% | **25.88%** | 32.28% |
| 1,000 | 14.53% | 19.36% | 23.84% | **19.24%** | 21.45% |

The [original 500 opening pairs](final-ladder.txt) give 64.93% at 30, with [78.55% for the selected checkpoint](peak-ladder.txt). That subset is part of the larger match. Means above use raw wins, draws and losses.

### Does the lead at 100 survive different rollouts?

[Five fresh match seeds](repeats-100.txt) each cover all the same sequences in a new order, with new MCTS randomness. Each policy played 24,010 games here. The first match above is excluded from these means.

| Training seed and generation | 81001 | 81002 | 81003 | 81004 | 81005 | Mean |
|---|---:|---:|---:|---:|---:|---:|
| Seed 1, gen 15 | 29.02% | 30.41% | 29.03% | 30.06% | 29.45% | 29.59% |
| Seed 2, gen 15 | 40.71% | 41.96% | 41.82% | 39.65% | 41.33% | 41.09% |
| Seed 3, gen 15 | 49.40% | 49.49% | 48.38% | 49.09% | 49.22% | 49.11% |
| Seed 3, gen 5 | 51.93% | 52.39% | 51.95% | 52.72% | 51.71% | **52.14%** |

The early policy led in all five repeats. All three final policies fell short in every repeat. Repeating the search tests sensitivity to rollout randomness. There are still just three independent training runs.

Seed 3 [kept the solved outcome](../depth/direct.txt) on 517 of 742 positions at generation 5 and 533 at generation 15. It created double threats on 149 of 300 tasks at generation 5 and 132 at generation 15. Whether that tactical loss explains the match decline is unresolved.

## 2. Recursive composition on the same experience

Each arm starts with the actual generation 10 policy of its training seed. For each of steps 11–15, it gets the same 4,000 training examples from the preceding generation's 600 games. Each step adds two rounds of four scalar weights with four Adam passes per round and shared batch orders. All arms add 40 weights, finishing with 144, 176 and 224 respectively for seeds 1–3. The replay isolates representation changes. The experimental policies never generate subsequent training games or enter qualification.

The control adds ordinary spatial templates. A relationship fires for a move when A fires there and B fires at another legal move. Either input can be an earlier relationship. The learner ranks candidates by differences in residuals and rejects duplicate activation patterns on the training data. It receives no tactical labels. In each fixed-depth arm one slot per round is reserved for the deepest eligible level up to the cap when supported. Adaptive growth ranks all eligible candidates together. Ten growth rounds bound its possible depth.

### Playing strength and retention at step 15

Each match uses 500 paired openings per training seed. Solved accuracy measures preservation of the game-theoretic outcome on 742 positions. Double threats are one of six open tactical levels of 300 positions each. Gains and losses count individual answers that changed between generation 10 and step 15, summed across all six levels and three seeds. The control is a new fit on replayed data, separate from the original generation 15 policies above.

| Arm | Actual depth | vs 30 | vs 100 | vs control | Solved | Double threats | Gained / lost |
|---|---:|---:|---:|---:|---:|---:|---:|
| Ordinary templates | 0 | **65.27%** | **40.02%** | — | 65.72% | 37.33% | 301 / 317 |
| COMPOSE-001 | 1 | 59.83% | 35.88% | 45.77% | 65.14% | 36.67% | 207 / 313 |
| COMPOSE-002 | 2 | 60.10% | 34.82% | 46.27% | 65.00% | 35.67% | 207 / 322 |
| COMPOSE-003 | 3 | 61.82% | 36.47% | 46.23% | 65.14% | 35.78% | 221 / 303 |
| COMPOSE-004 | 4 | 61.80% | 35.53% | 47.28% | 64.78% | 36.56% | 210 / 289 |
| COMPOSE-005 | 8 | 61.40% | 36.08% | 47.33% | 64.82% | 36.44% | 211 / 298 |
| COMPOSE-006 | 4 / 2 / 2 | 60.33% | 36.35% | 45.98% | 65.59% | 37.11% | 201 / 304 |

Ordinary templates won every comparison on mean score against 100. Adaptive growth stayed shallow. No arm improved the total number of correct tactical answers over its starting point.

### What actually depended on deeper computation?

The [removal log](effects.txt) covers 2,160 individual removals over five steps, plus cuts removing every relationship at or above each depth. Removing a node also recomputes its descendants. The tests cover the solved exam and the first five tactical levels. The sixth, force to the end, is included in retention only. A node helps when its presence turns an incorrect move into a correct one, and harms in the reverse case.

* At depth eight, 52 of 120 learned relationships had depth greater than one. Later relationships used 38 of the 120 as inputs. Removing 114 individually changed at least one choice. Adaptive growth had 31 above depth one, 19 reused and 113 that changed a choice.
* Removing just level eight changed 11 exam decisions and 38 tactical decisions across seeds. Keeping that level helped one exam answer and harmed two. It helped six tactical answers and harmed thirteen. The deepest layer had a small negative net effect on these tests.
* Of the first 24 relationships added in COMPOSE-005, 22 affected a tested move at step 11. Of those, 21 still did at step 15. Only **2 of 8** with a positive net exam contribution stayed positive at the endpoint. For tactics it was **5 of 8**. All nodes survive structurally by design. Their usefulness can change as other weights and dependencies change.

These are interventions on fitted graphs. They measure immediate dependence without retraining. They give no evidence yet that a deeper relationship represents a forced sequence.

### Cost and the limits of equal-time matches

[Training measurements](recursive-train.txt) use process CPU seconds for five steps, excluding common replay and evaluation. Exposure and weight counts were matched. Elapsed computation differed. [Match measurements](study.txt) include separate timings per player, per generation and per seed.

| Arm | Training CPU s | Direct µs/move | Opponent µs/move | Approximate time-matched score |
|---|---:|---:|---:|---:|
| Ordinary templates | 2.31 | 1.61 | 1.87 | 84.88% |
| COMPOSE-001 | 0.60 | 1.70 | 1.89 | 87.10% |
| COMPOSE-002 | 0.57 | 1.65 | 1.89 | 86.88% |
| COMPOSE-003 | 0.57 | 1.68 | 1.87 | 86.42% |
| COMPOSE-004 | 0.57 | 1.66 | 1.83 | 86.17% |
| COMPOSE-005 | 0.56 | 1.68 | 1.87 | 86.60% |
| COMPOSE-006 | 0.57 | 1.69 | 1.87 | 86.32% |

Three calibration matches of 100 pairs on separate random streams set an integer simulation budget. At step 15 this produced 1, 2 and 3 simulations across seeds for every composition arm and 1, 3 and 3 for the control. One simulation only expands the root, leaving the first legal move to win the tie. At these budgets overhead and rounding dominate. Treat the scores as a timing diagnostic. They cannot establish the equal-time milestone or rank the representations reliably.

## 3. Stronger teachers and progressively less search

For each mixed run, take 6,000 unique positions with at least two legal moves from generation 15 experience, plus 512 from held-out games. Remove duplicates and horizontal reflections across the splits and exclude the solved and open tactical positions and their reflections. On each board, record conventional MCTS root visit shares at four budgets along the same search. Fit a fresh 128-template student for each budget using 16 rounds of eight templates. The student receives no solver labels.

This separates the cost of making labels from the distribution of training boards. It tests one round of imitation. It does not measure the effect of running a complete self-play loop at each teacher budget.

The four middle columns give points against the same conventional 100-simulation opponent, with 500 paired openings per student. Positive student budgets use the learned prior and random rollouts. Zero uses the policy directly. The last column pits that direct student against its own teacher budget over 100 paired openings per seed.

| Teacher simulations | Student 100 | Student 30 | Student 10 | Student 0 | Direct vs own teacher |
|---:|---:|---:|---:|---:|---:|
| 300 | 59.70% | 32.97% | 18.47% | 26.12% | 9.58% |
| 1,000 | 64.03% | 35.98% | 20.20% | 25.70% | 6.92% |
| 3,000 | 63.73% | 41.63% | 25.10% | **27.82%** | 3.75% |
| 10,000 | 64.07% | 40.63% | 24.42% | 22.43% | 2.17% |

| Teacher simulations | Teacher solved / 742 | Direct student solved | Direct vs 30 |
|---:|---:|---:|---:|
| 300 | 632 | 63.61% | 58.40% |
| 1,000 | 655 | 63.70% | 57.27% |
| 3,000 | 673 | 63.39% | 54.80% |
| 10,000 | 679 | 60.65% | 47.57% |

The teachers improved on the solved exam as their budgets increased. None of the 12 students surpassed its teacher overall on these unseen positions, although each got 17–40 answers right that its teacher missed. Increasing the cost of labels alone did not reliably improve direct play. For three teacher budgets, the direct policy averaged more points against 100 than the same policy given ten simulations. A small amount of search can change a good choice for the worse.

[Training and direct tests](teachers.txt) · [Search withdrawal](withdraw.txt) · [Saved students](students/) · [Final replay graphs](graphs/)

## Next test

Use the gap between seed 3's generations 5 and 15 to investigate retention. Compare ordinary growth with a mixture of new spatial templates and relationships at the same weight and example budgets. Separately test replay of earlier search decisions. Keep tactical labels out of training and reserve fresh match streams for the final comparison. Require every independent training seed to score above half against 100 while retaining earlier tactical performance. Report per-position gains and losses alongside aggregate scores.

## Reproduction

From the repository root, with the same Knotrail dependency as the main project, run the following. The training commands can be skipped when the three mixed pilots are present.

```sh
cargo build --release --bin zero
for s in 1 2 3; do
  scripts/experiment.sh --train-only starts "$s" 15 600
done
scripts/composition.sh all 8
```

The stages are `ladder`, `recursive`, `teachers` (includes withdrawal) and `withdraw`. The last uses the saved student policies without the pilot repositories. To repeat just the five match seeds use `scripts/direct-ladder.sh 8 --repeat-only`. To test one saved graph with and without its relationships run

```sh
target/release/zero direct --files results/composition/graphs/3-15-COMPOSE-005.composition
```

The scripts replace the corresponding result logs. Timings and the integer budgets chosen from them can vary by machine and load. The experimental graphs are standalone artifacts outside the production learning loop.
