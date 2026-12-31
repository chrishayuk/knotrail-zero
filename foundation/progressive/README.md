# When should Zero take over?

**Foundation 2 Direct RC1 remains an internal candidate. Foundation 1 Direct remains the competitive reference.** The frozen Othello build beat Foundation 1 on both new panels. Learning how far to extend its authority failed the registered test. No release or championship action follows.

[Inspect the decisions offline](Boundary.html) · [Run the notebook](WhenToPlay.ipynb) · [Reproduce](RUN.md) · [Frozen builds](references.json) · [Plan](PLAN.md) · [Scope and follow-ups](BOUNDARY.md) · [Methods](METHOD.md)

## What the earlier moves changed

The new layers sometimes handed RC1 an endgame that it was less able to finish. We played the original and extended players against the same Foundation 1 opponent, preserved both resulting paths until 16 empties, then replayed both endings with our side controlled by Foundation 1 instead. This separates the effect of the earlier decisions with a common reference finish from their interaction with RC1.

| Learned boundary minus original RC1, percentage points | Panel 1 | Panel 2 |
|---|---:|---:|
| With RC1 finishing | −2.69 [−4.43, −0.94] | −2.26 [−3.86, −0.66] |
| With Foundation 1 finishing | −0.13 [−1.83, +1.56] | +0.21 [−1.56, +1.99] |
| Change in the benefit of an RC1 finish | −2.56 [−4.43, −0.68] | −2.47 [−4.18, −0.77] |

These are paired 95% intervals across openings. The interaction was negative in all five histories that extended play on each panel. The sixth retained the original policy. Intervals across the six histories were [−5.26, +0.15] and [−5.10, +0.15]. Both panels used the same fits. Evidence for these specific players is stronger than evidence for new training runs. The comparison establishes compatibility with a particular finisher and opponent. Other finishers could rank the resulting positions differently.

On a post hoc examination we followed each path to six empties and checked whether our frozen remaining strategy wins against every legal reply. Earlier terminal results count as played. Across 3,072 history and seat outcomes per panel, the number of winning finishes fell **1,443 → 1,371** (196 gained, 268 lost) and **1,425 → 1,355** (183 gained, 253 lost). These guarantees start at the reached positions. Earlier play against Foundation 1 is empirical. The checks never supplied training labels. See [first](results/one-finish.json) and [second](results/two-finish.json) examinations.

## Learning the boundary

We froze the six original pairs of six- and sixteen-empty builds before comparing extensions. Build 0 was designated by index. The original per-phase refusals remain in force. All Zero players are search-free. Against Foundation 1 Direct VALUE fit 1, each examination uses 256 fresh legal opening pairs with colours reversed. Scores are wins plus half draws as a percentage of games.

| Policy against Foundation 1 | Panel 1 | Panel 2 |
|---|---:|---:|
| Six-empty, mean of six fits | 53.58% | 55.73% |
| **RC1 build 0** | **54.98%** | **54.59%** |
| RC1, mean of six fits | 56.53% | 55.97% |
| Learned cutoff, mean of six fits | 53.84% | 53.71% |
| Cutoff transferred from the other five fits | 54.36% | 52.65% |
| Learned context inside 17–32, without the empty count | 55.40% | 54.00% |
| Random eligibility, same number of empty counts | 55.26% | 54.35% |

Build 0 scored [51.86, 58.11] and [51.48, 57.70] at 95% across openings. The family advantage over six declined from +2.95 [0.79, 5.10] to +0.24 [−2.04, 2.53] points. Sixteen has no established general advantage over six.

On 64 private paired starts per history the learner chose **19, 20, 16, 19, 22, 19** from all integer cutoffs 16–32. Development score rose from 54.30% to 56.45%. Every leave-one-history-out selection chose 19 using substantially overlapping training sets. On fresh games the individual thresholds acquired 205 wins and lost 286 on panel 1, then acquired 179 and lost 256. Across fits the score differences from RC1 were −2.69 [−5.92, +0.55] and −2.26 [−5.46, +0.93]. In direct matches against their own RC1, extensions scored 48.62% and 48.40%. The random control matches permission counts, with potentially different numbers of changed moves. The predicates and candidate cutoffs were supplied. Only selection was learned.

## Where progression broke down

| New phase | Only this phase, panels 1 / 2 | All phases through here | Single-action change in score, pp |
|---|---:|---:|---:|
| 17–20 | 53.34 / 52.34% | 53.34 / 52.34% | +1.53 |
| 21–24 | 55.18 / 54.10% | 51.89 / 50.57% | +0.42 |
| 25–28 | 54.38 / 54.17% | 50.26 / 49.12% | +0.29 |
| 29–32 | 54.20 / 56.07% | 47.33 / 47.12% | +0.55 |

The final column tests an isolated choice on 128 other roots per phase and fit followed by RC1, averaged across the two teaching opponent roles. Its small positive estimates did not translate into repeated-use gains. In exploratory whole games allowing only the first actual change by the four layers cost 1.60 and 2.20 points versus RC1. Continuing to intervene cost another 7.60 and 6.66. The first-change test also changes the subsequent states visited. See [one](results/one-once.json) and [two](results/two-once.json).

| Forced 17–32 layers vs Foundation 1 | Panel 1 | Panel 2 |
|---|---:|---:|
| 64 balanced discovery positions per phase and fit | 39.37% | 38.77% |
| 128 | 45.44% | 44.53% |
| 256 | 49.95% | 47.54% |
| 512 | 47.33% | 47.12% |
| 512 with six selected products | 45.56% | 44.34% |
| 512 with six random products | 47.31% | 46.13% |
| 512 with Foundation 1 teaching our later moves | 48.60% | 47.48% |
| Foundation 1 teaching with CPU savings reinvested | 50.75% | 49.19% |

Admitting layers only on positive private single-action outcomes gave 48.94% and 48.50%. Larger samples helped initially. Eightfold evidence and the tested interactions failed to solve the problem. These specific products leave broader representation questions open.

Teaching with RC1 cost 244.09 CPU seconds over 12,288 discovery roots. Foundation 1 cost 178.28 seconds at equal evidence, or 246.56 seconds for 18,656 roots with reinvestment. These are marginal charges for teaching, fitting and private checks starting from the same frozen players. They exclude prior acquisition, alternative fits and examination. No lifetime acceleration was established.

## How reliable were the labels?

On independent uniform-opponent draws with RC1 continuing, the same favourite was selected with tie-adjusted probabilities 13.4%, 11.1%, 12.6% and 9.4% by phase. Independent uniform choices among legal moves would match 11.0%, 9.9%, 9.4% and 8.9%. Including a shared deterministic Foundation 1 role increased agreement to roughly 41–43%. The shared role makes these partly dependent. There is no clear monotone decline after allowing for chance. The test measures stability, not correctness.

On the final phase a single uniform tape gave a win for every available action on about 70% of private positions. We therefore registered an additional [opponent control](results/ablation.json) on 256 more fresh opening pairs with the original six histories. Uniform-only teaching scored 37.00%, alternating roles 45.31%, both 47.23%, fixed Foundation 1 alone 48.49%, unchanged RC1 56.80%. Removing the uniform role improved the point estimate by 1.25 points, with intervals [−0.72, +3.22] over openings and [−0.89, +3.40] over fits. The weak opponent alone was poor. Its inclusion has not been isolated as the cause of regression.

## External examination

Each opponent received 128 independent paired openings, shared among the compared players. The external policies were excluded from this campaign's training. They are known benchmark implementations. This is a fresh opening test without matched clock claims.

| Opponent | Foundation 1 | Six mean | RC1 build 0 | RC1 mean | Learned cutoff mean | RC1 mean minus Foundation 1, pp |
|---|---:|---:|---:|---:|---:|---:|
| [UCT 300](results/uct300-summary.json) | 55.47% | 60.03% | 59.18% | 59.99% | 58.85% | +4.52 [0.49, 8.56] |
| [UCT 1,000](results/uct1000-summary.json) | 40.43% | 44.27% | 46.29% | 47.14% | 45.74% | +6.71 [2.38, 11.03] |
| [AlphaZero General Direct](results/azg-summary.json) | 23.63% | 24.77% | 26.76% | 26.60% | 26.46% | +2.96 [−0.32, 6.25] |
| [Edax level 1](results/edax-summary.json) | 13.28% | 14.91% | 12.89% | 13.93% | 13.93% | +0.65 [−1.79, 3.09] |

For build 0 alone the paired advantage over Foundation 1 against UCT 300 was +3.71 [−1.70, 9.12] points and against UCT 1,000 was +5.86 [0.64, 11.08]. Its absolute score against UCT 1,000 remains below parity. None of the four family comparisons with six excluded zero. These are secondary intervals over openings, without multiplicity correction.

## Audit and next experiment

Learn alpha recorded experimental permissions, acquisition evidence and historical pins. Zero supplied the game, operators, phases, candidate search, labels and qualification criteria. Known root symmetries were excluded across partitions. Intermediate states can overlap and early historical ancestry is incomplete. See the [first](results/one-summary.json) and [second](results/two-summary.json) paired records and [native parity](results/native.json). A separate Rust scanner checked 886,918 teaching paths, both main panels, all external panels and the third opponent control. It also checked 18,432 endgame certificates or refutations. Native exports reproduced 982,295 recorded decisions. Counts include reused trajectories and sibling policies. They are audit counts, not independent sample sizes.

Next, fit only the 17–20 layer against its own repeated continuation and the exact frozen finisher. Cross the two teaching continuations with one or repeated changes. Compare against the same RC1 and six-empty controls on fresh histories, including the value of the finish at the reached positions. Keep a no-change option. The current evidence gives no reason to promote an earlier boundary.
