# What is one replay slot worth?

Connect Four · 28 December 2026 · RETAIN-009 to RETAIN-015, future value series

**An experience can repair the move it describes without improving later play.** Replaying one example increased the search support for Zero's decision on that example by 0.89 percentage points on average. The correlation between that change and the effect on later game scores was 0.017. The first learned admission policy underperformed uniform sampling. A simple average of the starting and final uniform policies improved match scores in all three seeds.

The experiment names follow the revised programme. The [earlier bounded rehearsal series](../rehearsal/README.md) used some of the same numbers for other questions. These results concern search-free policy updates unless explicitly marked otherwise. All students learned from search or game outcomes. External tactical tests ran after training. The sealed set stayed closed.

## RETAIN-009 · What changes when we spend one slot differently?

Start at the mixed-start policies from generations 8, 11 and 15 of each of three seeds. In each of nine windows, sample 64 pairs of distinct decisions from completed self-play continuations. Both branches have the same parent. A keeps one example, B keeps a random substitute. A pair measures **relative** value at fixed cost. It cannot say whether leaving the slot empty would be better.

1. Generate policy-guided search targets at 100 simulations per move from random legal starts. Sample moves in proportion to root visits. Keep the played action, remaining length, reward estimates, outcome and teacher visit shares.
2. Fit two batches of 63 shared positions plus the chosen example, then two batches of 64 shared positions without either candidate. Each update has two Adam passes. The parent generated the shared experience. This isolates the training effect of a single slot while holding future data fixed. It omits feedback through changing which games the learner plays.
3. Materialise each final candidate as a private Knotrail revision, read it back, check equality and check that the parent tip never moved. The four intermediate updates run in memory. Pair files record both board keys, features, scores, parent and final trial identifiers.
4. Play the direct candidate against the frozen direct parent to termination in both colours at 128 different starting positions. Qualification roots exclude the training examples and their reflections within each window. Repeat with another training sequence and 128 other starts. The crossed check plays both final candidates on both populations.

The 576 pairs produced 2,304 private endpoints. The original comparison used 589,824 games. A separate rerun reproduced all nine pair files byte for byte and supplied the additional crossed outcomes. Repeated games share boards, opponents and training data. The number of games does not equal the number of independent learning histories.

| What changes between measurements of the same pair? | Correlation of score differences |
|---|---:|
| Evaluation starts only | 0.037 |
| Subsequent training only | 0.045 |
| Both | −0.022 |

Changing either component was enough to make the ranking unreliable at this budget. This could reflect small effects, sampling noise or interactions with later learning. We have little evidence here that an example has a stable scalar value across contexts.

## RETAIN-011 and 012 · Can we predict future usefulness?

Fit a linear ridge model to differences in ten features and the corresponding differences in terminal match points. Features describe visit concentration and gap, policy uncertainty, discrepancy from the teacher distribution, search reward gap, terminal outcome, surprise relative to the played move's reward estimate, remaining length, ply and activation overlap. The search reward gap compares the most visited move against the highest estimated reward of the other visited moves. It is noisy and can be negative.

For each deployment seed, exclude every window and repetition from that seed when fitting. Scale feature differences by root mean square and use a ridge penalty equal to 10% of the diagonal before shrinkage. Training uses only the original pair scores. The crossed outcomes and external assessments never feed the predictor.

| Held-out seed | Correct preferences / non-ties | Mean advantage over a random choice |
|---|---:|---:|
| 1 | 109 / 173 | +0.0590 pp |
| 2 | 87 / 181 | −0.0051 pp |
| 3 | 91 / 186 | −0.0148 pp |
| Pooled | 287 / 540 | +0.0131 pp |

The observed advantage counts the chosen score minus the mean of the two alternatives, including ties. See [predictions](predictions.txt), [coefficients](models.txt) and [example branch records](pairs-1-8.txt). The pooled correlation of predicted and observed differences was 0.030.

**Redundancy and transfer.** We estimated overlap by the frequency of distinguishing teacher-preferred move activations in a reference sample. The four overlap quartiles from low to high gained 0.99, 1.29, 0.69 and 0.59 percentage points in support on the replayed positions. Their corresponding mean terminal game effects relative to the paired alternative were −0.006, −0.024, +0.029 and +0.002 points in percentage terms. This proxy did not establish a useful ordering for transfer. It does not measure true substitutability.

**Reacquisition.** In each seed, take 64 newly sampled positions where the starting policy chose the historical search's majority move and the final Uniform player disagreed. Fit eight more updates on copies of the final player. Each update replaces one of 64 fresh examples with the missed example in the targeted branch. Both branches receive the same 63 other examples. The control uses all 64 fresh examples. The [decision histories](reacquire.txt) preserve the eight outcomes in order.

| Agreement with the historical majority move | Repeated replay | Control |
|---|---:|---:|
| After one update | 57 / 192 | 32 / 192 |
| At least once | 141 / 192 | 71 / 192 |
| At update eight | 122 / 192 | 30 / 192 |
| At all of the last three updates | 92 / 192 | 13 / 192 |

Even eight exposures did not consistently restore agreement. The cases were selected for disagreement, and the teacher can be wrong. This measures effort to recover a specific move under one procedure. It does not measure the cost of relearning an entire strategy.

## RETAIN-010, 014 and 015 · Does it compound?

Each of six methods made 100 policy updates in each of three experimental Knotrail histories, starting at generation 15. The same fixed vocabulary of 168, 232 or 240 terms was used throughout each seed. Each step spent 256 search decisions at 100 simulations, replayed 64 decisions from 1,024 stored positions and fitted two passes. The archive was seeded separately with self-play from the starting holder. A partially completed last game can supply current lessons. Only completed paths enter memory. All methods install every update in isolated histories so acceptance thresholds cannot change the number of updates. These are policy-only steps. Joint policy, value and structural learning over 100 full generations remains unqualified.

The original six methods admit decisions from non-overlapping four-ply fragments aligned to the end of the game. Short prefixes are discarded for admission. Uniform samples individual examples. Grouped stores four-ply fragments together but draws individual examples. Linked also retrieves them together. Protected freezes 56, 63 and 77 starting weights whose removal reduced support on a historical sample. Uncertain weights admission by low policy confidence. Future uses the held-out terminal-return predictor. The two weighted methods use exponential priority sampling with log weights clipped to ±2. Future divides its predicted effect by 0.001 before clipping, a design choice that can amplify noisy predictions. The predictor stays frozen. Average is the midpoint of the starting and Uniform policy weights at each checkpoint, with no separate training or extra terms.

### Independent qualification

External evaluation reopens all 72 trained checkpoints and checks their identities and templates. The [scores](scores.txt) and [per-case ledger](answers.txt) cover 87 policies including starts and averages. The assessment uses 742 solved positions and six groups of 300 tactical positions after excluding 788,963 recorded roots up to reflection. This covers prior pilot lessons, branch and stream logs, adaptation samples and earlier diagnostic ledgers. Filtering concerns roots, not every intermediate state. All checkpoints use the same evaluation set and the same 2,401 four-move openings in both colours against conventional MCTS 100, stream 982106.

| Method | Match points at 25 | At 100 | Solved / 742 | Doubles / 300 | Forced wins / 300 | New / lost answers |
|---|---:|---:|---:|---:|---:|---:|
| Starting policy | — | 40.47% | 516.0 | 139.3 | 97.7 | — |
| Uniform | 41.89% | 39.87% | 506.0 | 165.3 | 68.7 | 242.0 / 218.7 |
| Grouped | 37.66% | 38.58% | 498.0 | 174.0 | 69.7 | 244.7 / 213.7 |
| Linked | 38.06% | 38.98% | 498.7 | 164.7 | 73.0 | 242.3 / 212.0 |
| Future | 39.43% | 37.95% | 488.7 | 172.3 | 64.7 | 249.3 / 237.0 |
| Protected | 39.97% | 38.51% | 501.7 | 162.3 | 77.0 | 223.3 / 205.3 |
| Uncertain | 37.75% | 39.57% | 498.0 | 167.7 | 68.3 | 240.7 / 216.3 |
| Average | 43.88% | **43.97%** | **522.7** | 156.3 | 93.3 | 123.3 / 75.0 |

Position counts are three-seed means at the final step. Turnover pools all seven task families within each seed relative to its own starting policy. Vocabulary and replay capacity are fixed. Published history storage grows. The original six histories reported 14.5–26.5 MB of published segments by step 100.

### Confirmation after freezing the average

Three fresh opponent streams 984210–984212, the same complete opening population, 14,406 games per cell. See [wins, draws and losses](confirm.txt). These are repeated measurements of three training histories.

| Training seed | Starting | Uniform at 100 | Policy average |
|---|---:|---:|---:|
| 1 | 30.14% | 31.94% | 34.71% |
| 2 | 41.78% | 37.54% | 43.87% |
| 3 | 49.48% | 50.56% | 54.92% |
| Mean | 40.47% | 40.01% | **44.50%** |

The average improved match scores in every seed. It lost 10 and 7 forced wins in seeds 1 and 2 and gained 4 in seed 3. Seed 3 lost four solved answers. The joint retention goal remains open.

### Future learning efficiency

On disposable copies, fit four more 64-example batches from the starting player's search and measure completed games after each batch against that frozen player. Each seed uses four separate sequences of lessons and 512 held-out starting positions per sequence, playing both colours. The starting player rose from 50.00% to 51.00%. Uniform moved from 53.72% to 53.04%, Future from 52.16% to 52.81%, and Average from 53.38% to 52.51%. Different initial strengths and one teacher limit interpretation. There is no demonstrated gain in learning efficiency. See the [first seed's adaptation curve](adapt-1.txt).

### Where a forced win breaks

Replay the exact assessment defence. At every move by Zero, verify that the position remains won. The [turn ledger](turns.txt) counts Zero's decisions through the first failure, or through termination on a success. Replay each lost case with the earlier player handling just the first decision, then again with the earlier player handling only the continuation. All original endpoint scores were rechecked.

| Final method | Wins previously made and now lost | Failed on move one | Failed later | Recovered with earlier first move | Recovered with earlier continuation |
|---|---:|---:|---:|---:|---:|
| Uniform | 152 | 40 | 112 | 40 | 94 |
| Linked | 143 | 41 | 102 | 30 | 83 |
| Future | 159 | 45 | 114 | 41 | 94 |
| Average | 69 | 12 | 57 | 17 | 49 |

These are pooled seed-position counts. The two recovery columns can overlap. Changing the first move can change the rest of the line. For Uniform, 112 of 152 losses (73.7%) came after the first move, including 75 on Zero's third decision or later. Later turns offer more opportunities to fail. The counts locate the breakdown and do not establish a higher risk per decision late in play.

### Follow-up with complete self-play continuations

We reconstructed the original Uniform training streams from published revisions and checked every recorded self-play board in order. Two new students per seed trained for 100 updates on these same streams. Their shared store holds complete paths from random starts through termination, admitting games by random priority subject to a 1,024-position cap. They use identical fresh examples, fitting schedules and capacity.

One draws 64 scattered decisions without replacement. The other randomly orders the stored games, starts at a uniform offset on a ring and takes 64 contiguous decisions. This includes complete continuations inside the window and can cut paths at its boundaries. Both shuffle the selected lessons before fitting, so the treatment changes which examples travel together. Each decision still has its own target.

| Replay from the same games | vs MCTS 100 | Solved | Doubles | Forced wins |
|---|---:|---:|---:|---:|
| Scattered | 40.91% | 509.0 | 164.0 | 76.3 |
| Contiguous | 39.96% | 503.3 | 168.7 | 74.0 |

The [matches](whole.txt) and [answer ledger](whole-answers.txt) show no consistent gain from grouping alone. An explicitly learned dependency between the earlier decision, later responses and eventual outcome is still untested. We used the search's estimates for alternative actions as features. We did not store full counterfactual alternative lines.

## RETAIN-013 · Choose between complete historical players

This separate test uses the [earlier 30-generation study](../context/README.md). For each seed, the early and late experts each search with 300 simulations on the same 4,096 training roots. When they disagree, finish each proposed line with the direct averaged policy playing both sides. Fit a linear selector to the difference in outcomes using the two evaluations, confidence, disagreement, ply and legal count. On 2,048 additional roots per seed it chose the better move in 358 of 670 comparisons with different terminal results.

For actual games, the [selector](selectors.txt) examines both players' current outputs and chooses a single complete policy and evaluation before spending 300 simulations at each turn. Against the full averaged player at 300 simulations, [paired matches](selection.txt) yielded 46.97% for Early, 42.03% for Late and 45.13% for Select. Each matchup used 250 four-ply opening pairs per seed. Extra selector computation was not time-matched. This first selector did not outperform the stronger fixed endpoint.

## What to test next

Estimate the return of preserving a **set of related decisions**, including the first decision that turns a won line into a draw or loss. Generate that signal with paired self-play continuations and independently vary the future training sequence and opponent. Require a repeatable ranking on unseen histories before trusting it with admission. Keep the average and a scattered replay student trained on the identical stream as controls. Use solved tasks only to measure transfer.

## Reproduce and audit

From the repository root, run `python3 scripts/future-audit.py` to reconstruct the tables from the saved ledgers. Scores named `points2` count wins twice and draws once. The audit checks ranker predictions, matched features, outcome counts, budgets and per-position answers. Private trial identifiers are reproducibility records. Recreating private graphs requires rerunning the corresponding trials.

For a fresh run use the [mixed pilot exports](../retention/README.md), earlier retention and rehearsal answer ledgers, and the [context study](../context/README.md) models and questions. With the pilot repositories present, regenerate the exported policies and lessons as needed.

```sh
cargo build --release --bin zero
scripts/retention.sh data 8
WORK=work/future-new OUT=results/future-new THREADS=8 scripts/future.sh
```

The [runner](../../scripts/future.sh) builds the binary and runs all stages. Only dedicated experimental repositories receive publications. Timings vary by machine. The [implementation](../../src/bin/zero/retain/rehearsal/future/) includes the matched continuations, ranker, self-play streams, historical selector, intervention tests and complete-game controls.
