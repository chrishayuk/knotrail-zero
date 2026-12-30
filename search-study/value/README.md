# VALUE · When should Zero change its mind?

[Protocol](protocol.md) · [Methods](methods.md) · [Replication plan](replication.md) · [Reproduce](reproduce.md) · [Earlier ADDRESS study](../inquiry/README.md)

**Extra observations improved six-empty decisions in two independent samples. The learned policy for choosing the observation did not beat fixed local interactions. In whole games it trailed local by 3.54 percentage points.**

Intervals are paired 95% estimates conditional on three fits. Secondary comparisons are exploratory.

## First examination · 2,048 fresh six-empty games

Keep the proposal fixed. A cheap decision can already use three
score-head comparisons and the margin between the two leading legal
moves. A separate learner predicts what each of four investigations
would add. The final judgement can keep the original action. One
investigation reads 24 contrasts on the same frozen activation maps.
There is no tree search in these players. Only UCT visits supplied
training targets. Exact outcomes enter after all choices are recorded.

Across 6,144 decisions the proposal made 745 errors. **496 could be
completely repaired by the runner-up** (66.6%). The runner-up was
strictly better 508 times. A loss can become a draw and still miss a
win. The earlier 73.7% estimate came from different competitive games,
phases and positions. It is not an invariant of this player.

### VALUE-001 and 002 · Recognising trouble

| Ranking test | Mean AUROC | Baseline using small margin | Cases in top quarter | Available |
|---|---:|---:|---:|---:|
| Leader is suboptimal | 0.544 | 0.524 | 203 | 745 |
| Runner-up strictly improves outcome | 0.555 | 0.527 | 135 | 508 |

An AUROC of 0.5 is chance ranking. These cheap scores provided little
separation. They were trained to predict search preferences and tested
against exact game outcomes. [By fit](results/prediction.csv)

### VALUE-003 to 005 · What to inspect and whether to pay

| Player | Optimal | Rate | Repaired | Spoiled |
|---|---:|---:|---:|---:|
| Proposal | 5,399 | 87.87% | — | — |
| Cheap decision alone | 5,399 | 87.87% | 112 | 112 |
| Fixed local interactions | 5,530 | 90.01% | 230 | 99 |
| Fixed global counts | 5,509 | 89.66% | 206 | 96 |
| Uniform random family | 5,474 | 89.10% | 201 | 126 |
| Learned family | 5,496 | 89.45% | 197 | 100 |
| Decline nonpositive reads | 5,496 | 89.45% | 195 | 98 |
| Consolidated program | 5,501 | 89.53% | 195 | 93 |

The primary contrast, learned minus local, was **−0.55 percentage
points** (paired 95% interval −0.99 to −0.12). Learned minus uniform
random was +0.36 [−0.10, +0.82]. Giving a shuffled controller exactly
the learned mix of 1,276 local, 4,217 global, 67 single-hop and 584
two-hop investigations produced 5,511 optimal choices. Learned minus
shuffled was −0.24 [−0.55, +0.06]. This offers little evidence that
assigning the right family to each position drove the improvement.

The cheap decision plus the best available family in hindsight could
reach 5,733 optimal choices. The learned route realised 97 of those
334 net additional opportunities. Families disagreed on 2,852 decisions,
only 567 of which had unequal exact outcomes for the top pair.
The most useful question is which disagreements matter. [Opportunity](results/opportunity.csv)
· [Changes](results/audit.csv) · [All paired estimates](results/six.csv)

The highest predicted value quarter improved 76 outcomes and harmed 44
relative to the cheap action. The lowest quarter improved 27 and harmed
17. This modest enrichment did not beat simply prioritising narrow
margins. Natural admission kept 5,983 of 6,144 investigations. Skipping
161 reads preserved the aggregate optimal count and changed 24 choices.

| Admission with exactly 1,536 reads | Optimal |
|---|---:|
| Random | 5,416 |
| Predicted incremental value | 5,427 |
| Small margin | 5,432 |
| Predicted leader error | 5,443 |
| Predicted better runner-up | 5,448 |

With family counts also matched, margin scored 5,433, random 5,416
and learned value 5,427. Learned minus margin was −0.10 pp [−0.44, +0.25].
The exploratory 21-decision advantage for ranking by better runner-up over
value motivated the independent replication below.
[Matched allocations](results/matched.csv) · [Value quartiles](results/quartile.csv)

### A repair and a regression

In history 0, row 21, the proposal favoured H2. The global investigation
received an estimated return of +0.0385, the only positive estimate. Its
judgement selected C8, the only winning move. H2 loses. In row 19 the
local investigation narrowly ranked above global, +0.0794 against
+0.0777. Local alone recommended C7. The player traded a win at H1
for a draw. These are counterfactuals under optimal continuation, not
guarantees for a particular subsequent player. [Replayable paths](results/examples.json)

### VALUE-006 · Consolidation

A fixed 24-term program trained to imitate the adaptive decision agreed
on 5,516/6,144 decisions, including 1,256 of 1,570 swaps. It added five
optimal choices over its teacher (+0.08 pp, −0.29 to +0.46).
Importantly, it disagreed 628 times. Similar scores do not establish
behavioural equivalence or lossless substitution.

The adaptive numeric payload requires 3,248 bytes and the consolidated
one 680 bytes, excluding shared maps, base player, wire headers and
optional diagnostic heads. In the measured Python/Rust batch path,
incremental CPU averaged 27.74 µs per decision for routing, 26.51 for
decline, 20.27 local and 19.50 for consolidated execution. All use an
81.87 µs common batch path including map preparation. The unextended
scoring batch alone took 60.89 µs. These are means of three fit medians
over five repeats. Multiple child processes for different active
families affect timing. Match conclusions concern equal read budgets,
not equal wall clocks. [Raw timings](results/cpu.csv)

### VALUE-007 · Can Zero retire advice safely?

With mixed-phase training the learned route achieved 5,397 optimal
moves on the six-empty panel, compared with 5,496 for the specialist
fit. Rechecking the mixed bundles against later six-empty practice
visits and vetoing those with nonpositive returns reduced optimality by
12 decisions (−0.20 pp, −0.37 to −0.02). Rechecking the consolidated
program cost 19 decisions (−0.31 pp, −0.50 to −0.12). The veto fell back
to a cheap decision that could itself be wrong. This rule failed on a
distribution shift. Graph revision remains untested.

## Competitive play · independent mixed-phase fits

The tournament used the mixed-phase players frozen at 44a205a. The
six-empty specialists were never used in these games. All variants
are search-free against UCT 100 and share the same proposal. 160
fresh openings × two seats × three fits × 14 arms gave 13,440 games.
An additional 40 opponent randomness streams from the standard initial
board gave 3,360 games. Initial streams measure opponent randomness
conditional on one starting board. They are reported separately.

| Player | Paired openings | Standard initial board |
|---|---:|---:|
| Frozen proposal | 69.64% | 83.96% |
| Cheap decision | 68.02% | 81.67% |
| Local | 70.63% | 83.75% |
| Global | 67.66% | 81.25% |
| Random family | 68.75% | 80.83% |
| Learned route | 67.08% | 80.00% |
| Decline nonpositive reads | 67.60% | 79.58% |
| Consolidated | 68.59% | 81.46% |
| Remove judgement threshold calibration | 65.10% | 71.46% |

The primary paired estimate for learned minus local was **−3.54 pp
[−6.24, −0.85]**. Both families had the same direction, −3.75 on
uniform starts and −3.33 on mixed starts. Local minus frozen was
+0.99 [−1.08, +3.05]. Decline minus route was +0.52 [−1.46, +2.50].
Compiled minus decline was +0.99 [−1.28, +3.26]. The data support
keeping the reference player. Independent optimality on six-empty boards
and complete-game strength answer different questions.
[Scores and paired contrasts](results/scores.csv)

## VALUE-008 · Transfer of the procedure

Refitting the same algorithm to the three archived Connect Four streams
yielded the following raw rates of agreement with any highest-visit UCT
512 move. These are imitation measurements only.

| Player | 5,005 held-out decisions | 4,129 unseen including mirror exclusion |
|---|---:|---:|
| Proposal | 50.41% | 49.58% |
| Local | 51.83% | 50.50% |
| Global | 53.19% | 52.07% |
| Random family | 52.67% | 51.47% |
| Learned route | 52.41% | 51.27% |
| Consolidated | 51.91% | 50.86% |

On unseen positions, the learned route increased agreement against
the proposal in every history. Each individual game-level interval spans
zero. Global counts also increased it in all three histories and remained
numerically ahead. No solver or head-to-head claim follows.
[History and game-level estimates](results/cross.csv)

## Independent endgame replication

The second sample contains 4,096 fresh six-empty random games, one
position per game and three fixed players per position. No rotated or
reflected duplicate of a six-empty training board or the first panel
entered this sample. We chose the extra comparison after seeing the
first examination, recorded it at 87697a8, then ran it without refitting.

* **The quarter-budget lead did not replicate convincingly.** Ranking
  by better runner-up instead of estimated investigation value gained
  six optimal decisions out of 12,288, +0.05 pp [−0.19, +0.29].
  Its advantages over margin and random admission were +0.08 and +0.17
  pp, both uncertain. Mean ranking AUROC was 0.535 for leader error and
  0.551 for better runner-up.
* Local and learned routing both improved against frozen, +1.84 pp
  [1.36, 2.32] and +1.79 pp [1.33, 2.25]. The first panel's local
  advantage narrowed to six decisions. Routing minus local was −0.05 pp
  [−0.34, +0.25]. Routing beat a uniformly sampled family by 0.61 pp
  [0.25, 0.97]. Uniform choice also changes the mix of families. This
  comparison alone cannot attribute the gain to contextual allocation.
* Compiled minus decline was −0.15 pp [−0.40, +0.11]. The smaller
  readout retained similar aggregate performance. There is no declared
  equivalence margin and no claim that all strategies survived.

[Paired estimates](results/replication.csv) · [Prediction scores](results/ranking.csv)

## Decision and next experiment

Keep the production reference frozen. The most defensible positive
finding is that a small fixed collection of acquired tests can preserve
much of the teacher's aggregate endgame performance. Detecting when
to obtain a particular observation remains weak. Especially at a tight
budget, the gate must predict the difference between two noisy policies
before seeing either counterfactual outcome.

Next, make the strongest low-cost local decision the default and fit
a single optional investigation to its residual mistakes. Train on
disjoint games where the optional and local policies lead to different
choices. Retain a representative sample of agreements to estimate how
often an intervention matters. Separate confidence in the evidence,
probability that it changes the decision, benefit conditional on changing
it, and actual cost. Compare a fixed global alternative and a shuffled
assignment with the same observation counts. Require a fresh whole-game
gain before considering adoption.

These are also future research requirements for other consumers.
Record the information available before asking, the cost actually paid,
the result of declining, evidence reliability after the surrounding
computation changes, and downstream gains and losses. Keep the ability
to abstain. No change to QLM Foundation 1A, ORGANISE, the engine or the
championship players follows from this study.
