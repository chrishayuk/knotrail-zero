# Zero XV · Computational calibration

**A small amount of paired experience corrected a damaging allocation of switches in Connect Four.** At 32 examples per term, a constant adjustment to each frozen score turned −32 into +32 game points on stream A and −43 into +40 on B. A simple average of the incremental gain tied both results. Choosing among simultaneously approved proposals in live positions remains unresolved.

[Offline experiment](Calibration.html) · [Executable notebook](Calibration.ipynb) · [Reproduction guide](REPRODUCE.md) · [Registration](protocol.md) · [Live follow-up registration](live-registration.md)

## The question

Suppose a new computation proposes B where the current player chooses A. In the first stream, proposal 102-add-356 scored 61.13% in the paired teaching continuations. Keeping A scored 81.05% on the same examples. Authorising B because it scores above 50% would discard about 20 points per 100 cases. Here the useful quantity is the difference on the same decisions.

Let d be the paired change in game points and f the frozen XIV estimate. We added one constant to each term's score. For n examples the constant is the sum of (d − f) divided by (n + 8). Eight zero residuals shrink it toward zero. This preserves each term's internal order exactly. The training signal comes from two policy and four random continuation pairs per example with equal weight for each family. Each stream uses different calibration and evaluation positions. Exact continuation values enter only after freezing the estimates.

## CALIBRATE-001, 003–007 · How much can allocation change?

The primary test reuses six later additions from XIV on histories 102 and 103. We knew the terms and the earlier findings. Each fresh stream contains 192 six-empty disagreements per term. Each method gets exactly 192 switches across the 1,152 disagreements. The table gives total change relative to keeping every incumbent decision. A win is worth one, a draw half, and a loss zero under optimal play after the chosen action.

| Rule | A | B |
|---|---:|---:|
| Uniform random expectation | −28.92 | −24.50 |
| Equal quotas with XIV order | −14 | −13.5 |
| Frozen XIV | −32 | −43 |
| Allocate by challenger success, XIV breaks ties | +32 | +36.5 |
| Allocate by mean paired gain, XIV breaks ties | +32 | +40 |
| XIV plus shrunken residual | **+32** | **+40** |
| Subtract one estimated standard error | +32 | +40 |
| Unadapted XIII, its own order | +47.5 | +58 |
| Best allocation keeping XIV order | +55.5 | +59.5 |
| Unrestricted hindsight | +173 | +175 |

The registered improvement per 100 disagreements was **+5.56 [3.56, 7.68]** and **+7.20 [5.47, 9.81]**. Both 95% bounds passed. They resample calibration and test roots, conditional on the six terms. Mean squared error fell from 0.436 to 0.372 and 0.419 to 0.349. The hindsight ceiling uses dynamic programming over the attainable prefixes of each term's frozen ordering. No solver-labelled allocation was deployed.

The result came largely from concentrating switches. In archived term order (102 terms 347, 356, 357, then 103 terms 293, 297, 333), allocations were:

| Stream | Original XIV | Calibrated | Best frozen-order hindsight |
|---|---|---|---|
| A | 69, 24, 29, 28, 13, 29 | 0, 0, 0, 192, 0, 0 | 1, 1, 123, 55, 12, 0 |
| B | 86, 17, 22, 21, 18, 28 | 0, 0, 10, 182, 0, 0 | 0, 0, 44, 113, 35, 0 |

At the fixed quota, benefits kept improved from 45 to 68 of 212 on A and 36 to 69 of 204 on B. Harms prevented improved from 326 to 370 of 406 and 290 to 338 of 366. Most beneficial proposals still went unused. The primary test demonstrates the value of per-term evidence. It gives no evidence of an advantage for the richer correction over the simple gain rule.

**Removing the quota changes the question.** On these same challenge panels, accept every positive prediction. The calibrated rule yielded +63 and +81.5 points. The paired term mean yielded +61.5 and +76.5. Challenger score above ½ authorised 960 cases in each stream and yielded −85.5 and −79.5. The original XIV threshold yielded −74.5 and −65.5. These threshold results concern selected disagreements and cannot be interpreted as competitive scores.

### Evidence requirement

| Paired positions per term | 1 | 4 | 8 | 16 | 32 | 64 |
|---|---:|---:|---:|---:|---:|---:|
| A, net points at fixed quota | +35 | +40.5 | +52 | +45 | +32 | +32 |
| B, net points at fixed quota | −22 | +2 | +40 | +54.5 | +40 | +53 |
| A, fraction positive over 500 reordered samples | 59.2% | 89.6% | 99.4% | 100% | 100% | 100% |
| B, same sensitivity check | 64.8% | 89.8% | 96.8% | 99.8% | 100% | 100% |

The exploratory sign diagnostic matched all 12 term-by-stream directions at 8, 16 and 32 observations, falling to 11 at 64. Eight positions per term is a plausible next test here. Each observation required 12 continuations. The reordered samples reuse the same finite pools and tests. They cannot establish a minimum or supply 500 independent replications. The apparent decline with more evidence is compatible with noise and concentration on one term.

## CALIBRATE-002 · Why did XIII outperform XIV?

We paired each of the three old teaching streams with a newer one. We matched placement band, legal count, sign and coarse magnitude of the autonomous change, sampling without replacement. The common budgets were 761, 749 and 761 rows, 2,271 per judge. Feature inputs, depth, tree counts and bootstrap index draws were matched. Equal-size random subsampling controls the observation count. Each fit supplies its own ranking and allocation. These descriptive contrasts use the same primary exams.

| Source of teaching | Original A / B | Equal size, random A / B | Matched strata A / B |
|---|---:|---:|---:|
| XIII | 47.5 / 58 | 43 / 54 | 41 / 57.5 |
| XIV | −32 / −43 | 3 / 11.5 | 33 / 37 |

Matching improved the newer fit substantially over random subsampling, but the gap persisted. Both matched fits saw the same numbers per stratum, with different boards, policies, relationships, and within-bin outcome distributions. The comparison cannot isolate training diversity. The matched XIV fit accepted just 16 and 19 proposals at its native zero threshold, despite useful ordering under a forced quota. Training population composition deserves a causal follow-up.

## CALIBRATE-009 · Transfer

The second Connect Four task restored six previously untested terms against two incumbents from which three terms each had been removed. Othello retained five independently learned updates from histories 1–5, using the same Connect Four judge and local calibration. History 0 failed the unlabelled coverage screen, with at most 14 changes where 16 were required. We kept the threshold and registered the reduced panel before calibration. Both tasks retained the one-sixth rate.

| Task | Frozen A → calibrated | Frozen B → calibrated | Improvement per 100 and 95% intervals |
|---|---:|---:|---|
| Restorations | 28.5 → 42.5 | 23.5 → 38.5 | +1.22 [−2.78, 2.43] and +1.30 [−1.00, 3.34] |
| Othello | 1.5 → 17.5 | 23 → 26.5 | +1.67 [0.31, 3.02] and +0.36 [−0.99, 1.93] |

Neither transferred contrast replicated. At 32 examples autonomous signs agreed with the exact sample direction on 10/12 restorations and 5/9 Othello comparisons with nonzero exact mean. The five Othello updates received their own calibration evidence. This is no demonstration of zero-shot cross-game success.

## CALIBRATE-008, 010 · Live play

At each turn, three terms can separately challenge the same frozen incumbent. The largest positive estimate wins. Otherwise the original action stands. No inference search, quotas or updates during a game. The 32-position offsets were acquired at six empties and used across all phases. Each row below pools two histories and two streams, totalling 16,384 ordinary roots and 8,192 paired starts per task. The opponent uses the corresponding incumbent. Guarantee counts require winning against every legal reply under the fixed policy.

| Policy | Additions, gained / lost | Score | Restorations, gained / lost | Score |
|---|---:|---:|---:|---:|
| XIV | 42 / 32 | 49.94% | 404 / 189 | 50.61% |
| XIII | 22 / 2 | 49.95% | 204 / 28 | 50.97% |
| Challenger score | 52 / 51 | 49.98% | 429 / 281 | 50.60% |
| Paired gain | 44 / 19 | 50.04% | 349 / 185 | 50.87% |
| Uncertainty discount | 38 / 14 | 50.07% | 279 / 110 | 50.72% |
| Calibrated XIV | 44 / 18 | 50.03% | 338 / 155 | 50.89% |

The calibrated score intervals were [49.85, 50.22] and [50.47, 51.32]. Differences from XIV were +0.09 pp [−0.05, 0.23] and +0.28 pp [−0.10, 0.67]. Restorations lost 155 of 6,487 incumbent wins, well over the observed 0.5% allowance. Neither calibrated player met the joint criterion in both streams of a history.

On the calibrated additions' 156,225 turns there were 1,935 challenges and 31 occasions with multiple proposals, **zero offering different challenger moves**. In restorations, 1,269 of 153,802 turns offered distinct alternatives. Applying calibrated restorations successively yielded 166 / 61, 260 / 118 and 338 / 155 gains / losses relative to entry. The second and third steps each recovered one previously lost guarantee. These are frozen prefix admissions, with no later refitting. There was no sustained lossless progression.

### Independent conflict and preservation follow-up

The first results motivated [a second registration](live-registration.md). Each fresh panel contained 512 distinct-move conflicts per history. We held permission fixed, then compared taking the highest positive proposal with uniformly selecting among the positive offers. This separates ranking from refusing to change.

* On A, only 484/1,024 conflicts still had multiple different approved moves. Ranking gained −0.50 points per 100 conflicts [−1.65, 0.66] against that control.
* On B, only 132/1,024 remained contested. The difference was +0.24 [−0.33, 0.82]. No replicated advantage.
* The older XIII control repeated its joint qualification on history 103. On two new 8,192-root samples it gained 90 and 69 guarantees, losing 12/3,384 and 7/3,364 respectively. Scores over 4,096 paired starts per stream were 50.68% [50.25, 51.12] and 50.70% [50.26, 51.15]. The combined 159 gains and 19 losses are conditional on a history selected after the first experiment. History 102 failed the loss budget on A. XIII's success is a control finding, not a benefit of the new offsets.

## Interpretation

The primary result supports learning a baseline for each term before granting authority. In these data, the main improvement came from identifying profitable terms. Ordering approved alternatives remains a different problem. A strong next experiment would separate the base rate of useful changes from the strength of the within-term evidence. Compare the paired mean, the XIII control, and a monotone calibration with separate intercept and slope under matched evidence. Use naturally frequent conflicting proposals and new histories. Keep the incumbent explicit and evaluate the cost of missed gains as well as regressions.

For a predictive distribution the corresponding paired measurement can be the change in held-out log loss even when the winning token does not change. This is a research suggestion only. No changes were made to Knotrail Learn, QLM, ORGANISE or production players.
