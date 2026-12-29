# Zero III · What does the evidence justify?

**Leaving uncertain comparisons open improved the quality of Zero’s training evidence without producing a clear playing advantage.** On independently assessed positions, supported partial preferences correctly ordered 31,756 consequential pairs and reversed 1,683. The complete-set control got 26,140 right and reversed 2,037. The partial learner also retained fewer guaranteed wins in all three structural histories.

[Protocol](protocol.md) · [Models](students.sha256) · [Evidence](comparisons.csv) · [Search-free championship](scores.csv) · [Complete strategies](strategies.csv) · [Reproduce](../../scripts/investigate-study.sh)

## DIRECT-028 · Can Zero learn that A beats B while C is unresolved?

![A supported preference while the third move is unresolved](partial.svg)

On the recorded position above, even the lowest estimate for column 1 exceeded the highest estimate for column 5 by 0.1693, above the 0.10 margin. Neither comparison with column 7 cleared the margin. The learner therefore gets one preference among these three actions. The independent solver later identified a win, loss and draw, respectively. This example was chosen after assessment from the difficult historical cohort. [Move strings and observations](example.csv)

Each legal pair has three states. Support for A over B refutes the reverse preference. An unresolved pair incurs no ranking loss. A preference is provisional evidence. Only a terminal reply or an exhaustive verification establishes a game consequence with certainty. The published policy always selects a legal move, even when the evidence used for learning was incomplete.

The broader assessment used positions from random, rollout and Guided continuations on the previous 256-start family panel. We dropped the common opening decision, duplicates across all families, and positions present in training or its logged alternatives, including reflections and transpositions. There are 184,674 pairs of legal moves, of which **46,333 have different optimal outcomes**. Comparisons within a game are related.

| Evidence rule | Correct | Reversed | Same outcome | Unresolved | Unequal pairs covered | Correct among unequal pairs covered |
|---|---:|---:|---:|---:|---:|---:|
| Complete set | 26,140 | 2,037 | 44,023 | 112,474 | 60.81% | 92.77% |
| Difference of means | 34,804 | 2,713 | 62,950 | 84,207 | 80.97% | 92.77% |
| Supported partial | 31,756 | 1,683 | 48,153 | 103,082 | 72.17% | 94.97% |
| Supported with challenge | 27,225 | 678 | 31,469 | 125,302 | 60.22% | 97.57% |

Complete-set training ranks every action within 0.10 of the best four-search mean above every excluded action. It leaves within-group pairs unordered. The mean rule requires a gap over 0.10 between any two means. The supported rule requires the minimum of four estimates for A to exceed the maximum for B by more than 0.10. The challenger replaces the last two trials with independent searches that order responses through the learned evaluation alone. Equal perfect-play outcomes may still differ against fallible players.

### Did the distinction survive fitting?

A stricter test requires the **same third move** C to be unresolved against both A and B. Of 18,085 supported preferences meeting this condition, 4,034 were correct, 785 reversed the best outcomes and 13,266 distinguished ties. We replayed the actual raw scores on these held-out roots. Among the 4,034 correct preferences the original policy already ranked A strictly higher on 3,397.

| 576 terms | History 301001 | History 301002 | History 301003 |
|---|---:|---:|---:|
| Complete set | 3,482 | 3,475 | 3,497 |
| Supported partial | 3,467 | 3,479 | 3,496 |
| Supported gains / losses vs parent | 137 / 67 | 144 / 62 | 154 / 55 |

Even on the 1,340 useful partial comparisons absent from the complete-set targets on these boards, the respective counts were 1,126–1,135 for partial learning and 1,128–1,134 for complete-set learning. These are transfer measurements, with no claim that an individual training target caused a particular score change. [Strict score orderings](ordering.csv)

## DIRECT-025 and 026 · What can Zero anticipate?

A small logistic model learned to predict whether four later independently seeded Guided searches would move the early choice more than 0.10 below their preferred action. Its inputs are two pilot searches' score, absolute score, lead, disagreement, variation in the leading and most variable action, near-best count and legal count. Only self-play supplied the labels. It was frozen separately from the players. The depth and confidence results below are diagnostic.

| Ranking task | Cases | Events | Predictor AUC | Pilot margin AUC |
|---|---:|---:|---:|---:|
| Later search reversal, broader panel | 11,390 | 143 | 0.859 | 0.674 |
| Perfect-play mistake, consequential positions | 6,092 | 944 | 0.796 | 0.717 |
| Same after excluding immediate wins | 4,679 | 944 | 0.734 | 0.708 |
| Perfect-play mistake, historical conflicts | 274 | 123 | 0.567 | 0.562 |

AUC measures how often a randomly chosen error ranks above a randomly chosen success, with half credit for ties. The highest-risk fifth of the 6,092 cases contained 406 errors among 1,218 positions. The lowest fifth contained zero. These probabilities predict a later change of mind, so interpreting them as calibrated probabilities of perfect-play error would be misleading. The conflict cases are selected from training histories and measure a different distribution. [Confidence audit](confidence.csv)

Four ordinary searches agreed on 4,653 of the 6,092 consequential positions. **457 unanimous decisions were wrong** (9.82%). With two challengers among four searches, unanimity dropped to 3,593 and errors among those to 194 (5.40%). On the 274 difficult cases the respective counts were 35/97 and 11/40. The trials use independent random noise but share the same learned evaluation. [Agreement and coverage](consensus.csv)

## DIRECT-027 · Can Zero refute its own proposal?

Two pilots chose a move by their mean score. A challenge flags it when the second pair of searches prefers another move by over 0.10. To test a response, choose by the mean of all four trials. The pilot made 944 errors on the broader consequential panel.

| Follow-up | Errors flagged | Correct choices flagged | Repaired | Newly damaged | Final errors |
|---|---:|---:|---:|---:|---:|
| Two more ordinary trials | 36 | 52 | 66 | 59 | 937 |
| Two challengers | 310 | 561 | 222 | 180 | 902 |

Averaging can change close calls even without a flag. Among the difficult cases, errors fell from 123 to 120 with repeats and to 110 with challengers. The challenger also found 117 previously unseen immediate losing replies to the pilot on the broader panel. **All 117 were on boards where every move lost.** A concrete refutation of a move need not identify a better alternative. The grid referee replayed every recorded terminal counterexample. [Challenge outcomes](challenge.csv) · [One-reply witnesses](counterexamples.csv)

## DIRECT-029 and 030 · What deserves another search?

A range over all samples can only widen. For the allocation study, we instead used two independent running means per action, one per stream of alternating trials. Apply the same separation rule to their interval. Each nonterminal action first gets two samples. Allocate the rest in pairs up to six samples per action. Compare four schedules on the same legal pairs.

| Schedule | Correct | Reversed | Same outcome | Left open |
|---|---:|---:|---:|---:|
| Uniform four trials | 33,518 | 2,230 | 55,914 | 93,012 |
| Random within current quarter | 33,486 | 2,215 | 55,887 | 93,086 |
| Estimated information gain | 33,812 | 2,368 | 57,829 | 90,665 |
| Allow earlier open questions | 33,874 | 2,394 | 57,987 | 90,419 |

The [scheduler](../../scripts/investigate.py) estimates the entropy reduction in the three possible relations of each unresolved pair. It uses a Gaussian approximation with empirical variance plus a floor equal to the squared margin, five-point quadrature and two allocation rounds. It sums the estimated gain over incident comparisons, so shared information can be counted more than once. An action from an earlier quarter is eligible only if it participates in an open comparison. The carry arm stores trial counts and reconstructs the visible context from the immutable experiment log.

Across training histories, 738,944 of 49,904,256 simulations went to earlier questions (1.48%). **2,259 previously unresolved comparisons acquired an ordering and 1,125 earlier orderings reopened.** No old ordering reversed directly in one step. On the broader assessment, divided into four groups of 64 starts, 474 earlier comparisons acquired an ordering. Only 84 were correct consequential distinctions, 37 were reversed and 353 were ties. The scheduler prioritises changes in confidence. This experiment found little evidence that such changes are valuable enough for learning.

[History of each change](history.csv) uses +1 for A over B, −1 for B over A and 0 for open. Raw columns and move strings are zero-based. The [ledger audit](../../scripts/investigate_ledger.py) reconstructs the partial orders, checks budgets at each checkpoint and verifies that substituting values for unseen samples leaves the final scheduled targets unchanged. [History 1](schedule-301001.csv) · [History 2](schedule-301002.csv) · [History 3](schedule-301003.csv)

## DIRECT-031 · Did offline investigation improve both acquisition and retention?

We verified complete strategies against every legal defence on the same 3,122 historical and 1,376 filtered comparison roots as [the previous study](../objectives/README.md). The filtered cohort has 534 entry guarantees. These populations were reused. The following counts are means over the three 576-term streams. Gains are relative to the entry policy and can include recovery.

| Learner | Acquired | Lost | Final guarantees | Public accuracy | Direct vs ARENA |
|---|---:|---:|---:|---:|---:|
| Visit imitation | 39.3 | 38.3 | 535.0 | 74.42% | 24.43% |
| Complete set | 44.7 | 57.3 | 521.3 | 74.29% | 24.37% |
| Difference of means | 43.7 | 67.7 | 510.0 | 74.01% | 24.48% |
| Supported partial | 41.3 | 68.7 | 506.7 | 73.99% | 24.71% |
| Challenge | 41.7 | 78.0 | 497.7 | 73.95% | 24.27% |
| Uniform running means | 44.0 | 68.3 | 509.7 | 74.06% | 24.69% |
| Random | 45.7 | 67.7 | 512.0 | 74.06% | 24.30% |
| Information gain | 45.3 | 69.0 | 510.3 | 73.96% | 24.30% |
| Carry | 45.3 | 67.7 | 511.7 | 73.99% | 24.37% |

In the first history the partial player ended with 451 of the original 534 guarantees and 34 additions. Only 435 originals survived every publication. The complete-set control kept 469 and gained 38. The challenger had the lowest rate of reversed evidence on consequential pairs and the fewest final guarantees. Evidence quality and the consequences of fitting it need separate tests. [Identity and turnover](strategies.csv) · [Verification flags in model order](proofs.txt)

## DIRECT-032 · Search-free championship

The original parent scored 23.14% on 512 newly reserved six-ply starts. Each of 55 Zero entrants played the same frozen ARENA Direct on both colours. The grid referee checked all **56,320 games** and consistent ARENA choices on 38,710 distinct prefixes. A draw earns half a point. We paired scores by opening and used 1.96 sample standard errors for each interval.

| Frozen vocabulary | Complete set | Supported partial | Difference in percentage points, 95% interval |
|---|---:|---:|---:|
| 576 · 301001, primary | 24.51% | 23.83% | −0.68 [−2.02, +0.66] |
| 576 · 301002 | 23.97% | 25.05% | +1.07 [−0.17, +2.32] |
| 576 · 301003 | 24.61% | 25.24% | +0.63 [−0.70, +1.97] |
| 480 · 301001 | 23.97% | 23.44% | −0.54 [−1.75, +0.68] |
| 480 · 301002 | 24.41% | 24.17% | −0.24 [−1.68, +1.19] |
| 480 · 301003 | 24.66% | 24.46% | −0.20 [−1.15, +0.76] |

The primary comparison failed to establish an advantage. No entrant reached parity. Histories share the parent and assessment openings. [Scores](scores.csv) · [Games, ARENA listed first](matches.txt) · [Accuracy](accuracy.csv) · [Decisions, public panel then historical conflicts](decisions.txt)

## Budget and reproduction

The [protocol](protocol.md) and scheduling clarification were committed at `fb06070` and `8cfcad7`. The 144 learned checkpoints and reversal model were [frozen](students.sha256) at `1d41332` before examining external outcomes. The strict third-move and immediate-win analyses are exploratory. ARENA and solver values stayed outside autonomous training, scheduling and model selection. The original 256 confirmation openings remain reserved.

Each stream uses the same 1,024 training games, four quarters, fixed 480 or 576 terms, parent initialisation with added weights zero, and mirrored examples. The [fit](../../examples/investigate_fit.rs) performs two passes over all available positions per quarter. It uses squared hinge with unit margin, divided by the total number of legal pairs. Unresolved comparisons add no direct gradient. Shared weights can still change their order. Adam resets each quarter. Published players average the updated weights equally with entry. Visits use the existing cross-entropy target as a reference. Their first checkpoints exactly match the previous study.

The [bank](../../examples/investigate_search.rs) precomputes six normal trials and two challenges per nonterminal action using independently seeded Dirichlet root noise. Each learner sees only its scheduled probes. The pilot predictor is an auxiliary diagnostic, trained separately on the six ordinary trials. Every investigation arm receives the same **49,904,256 simulations** across streams, including four trials per nonterminal action on average. The primary two arms use identical searches, observations and fitting passes. Visit imitation uses the existing search logs alone. The bank also includes held-out assessment trials.

Simulation allowances are exact. Processor seconds depend on visited states, search type and scheduling. Search generation for the three complete training banks took about 946 user CPU seconds including unused trials and calibration games. In a replay, schedule construction over three histories took about 0.07 s for complete sets, 0.08 s for supported pairs and 1.75 s for carry. Fitting both widths across all histories took 1.73, 1.76 and 1.75 thread CPU seconds respectively, excluding feature extraction. No equal-clock claim follows.

Use the [prior dependencies and assessment assets](../zero-iii/methods.md) in a clean checkout. The runner regenerates the raw search results and training targets and checks their hashes. Historical timing observations are machine dependent.

```sh
shasum -a 256 -c results/investigate/freeze.sha256
scripts/investigate-study.sh
```

**Next test.** Hold the amount of supervision fixed and separate three types of comparisons using only self-play evidence. Compare a preference that changes the current leading action, one that only changes the order of lower-ranked alternatives, and one that challenges a previously successful continuation. Measure which survive fitting and improve complete strategies.
