# Does one discovery make the next easier?

**Yes in a restricted follow-up. The better short-horizon rule also
made the player worse at full games.** That difference is the central
qualification on this result.

## A rule found three times

Start with the frozen Championship II Direct scorer and its eligibility
filter. Recover its three stored shapes and expand them to incidences.
Each incidence with a currently playable location receives a triple
(number of own stones, opposing stones, playable locations). Try every
possible triple. Six operators count incidences, distinct linked cells,
and reductions after excluding a location or following a second link.
Use six thresholds and either polarity, 1,440 literals altogether.
The learner can apply a literal or combine two by intersection or union.
For pairs it tries the top twelve distinct useful first masks with each
second mask. Keep eligible moves passing the filter if any do, otherwise
keep the earlier set. Use the previous scores to break ties. No new
specialist weights or search during play.

For each action, play out adversarial alternatives to six plies including the
action, with terminal win, draw, loss scored +1, 0, −1. At the cutoff
give unfinished positions 0. This conflates ties and unresolved games.
There were 3,306, 3,306 and 3,283 sites where the labels distinguished
eligible actions in three 16,000-board acquisition streams. No external
opponent or solver entered this fit. All three learned **48 OR 102**
first. These are the two triples (0,2,2) and (2,0,2), with at least one
incidence containing the proposed move. The second clause in two runs
was **42 OR 96**, the analogous pair with one playable location.
The third run diverged. [Fit trace](records/compose/growth.csv) ·
[Literal dictionary](records/compose/library.csv)

On 16,000 fresh positions, first-step choices changed 1,935 times.
Their short-game values improved 270 times and worsened 35 times, a
gain of 1.46 percentage points in choosing a maximum-valued action
(95% interval 1.22 to 1.69). The individual operands gave 0.78 and 0.71
points. The first step also gained 1.40 points on the exploratory
shifted distribution. Magnitude of outcome change and accuracy against
the best legal move are different statistics. All predictions were
cross-checked between the Python fit and Rust executor. The short horizon
is the same in training and these evaluations.

## How that affected play

| Frozen filters | Fresh maximum choices / 16,000 | Wins / 384 | Entry wins lost | Solver panel | ARENA Direct | UCT 100 |
|---|---:|---:|---:|---:|---:|---:|
| Entry | 15,132 | 119 | 0 | 89.08% | 37.70% | 77.93% |
| First union | 15,365 | 122 | 0 | 88.19% | 31.84% | 75.20% |
| Two steps | 15,437 | 122 | 12 | 88.11% | 31.25% | 71.29% |
| Five steps | 15,416 | 122 | 12 | 85.50% | 25.98% | 66.02% |
| Five positive-only | 14,639 | 62 | 61 | 68.89% | 10.16% | 16.21% |
| Five simple counts | 15,391 | 120 | 15 | 85.53% | 20.51% | 68.75% |

The first union was locked as primary after validation. Its paired loss
against ARENA Direct was **5.86 points** (95% interval −10.45 to −1.26),
128 paired openings. Against UCT 100 the change was −2.73 (−7.32 to
+1.85). The 6,705 positions were scored after freezing. A short-horizon
improvement gives no licence to deploy. Later nested reductions did
execute but the evidence for useful recursion beyond the repeated pair
is weak. The pilot did not establish competitive advantage for the
richer grammar under equal discovery expenditure.

[Maximum choices and outcome changes](records/compose/qualification.csv)
· [All match results](records/compose/matches.csv) ·
[Games](records/compose/games.csv) · [External panel](records/compose/exam.csv)

## Replay a newly composed win

The verifier took the first 384 independent 24–28-stone positions
with multiple eligible moves. It examined every legal reply for a win
and stopped at the first refutation otherwise. All cases resolved within
the 4,096-decision limit. This is a **bounded, selected** population.
A gain here is relative to entry. Novelty across the entire historical
inventory is unknown. On five successive updates only the first added
guarantees with no observed entry loss. Equal win counts hid turnover.

[Recorded decisions](records/compose/witness.json) come from
`6221110644441622266106000` (zero-based columns). This is the first
new win that neither single operand guarantees. The original loses
after `025445133353`. The left-only player loses after `520445133353`.
The right-only player can be held to a draw by `03333331555524545`.
The union starts like the left operand, then departs after `520445`.
There are **193 distinct player boards and 187 terminal histories**.
The Rust memo table stores recursive proofs and rechecks immediate
wins, giving 213 calls. The independent column replay counts distinct
states and paths separately.

Run `python3 search-study/iii/witness.py` with only the standard library.
It checks the strategy table, all legal defences and the refutations.
Add `build` after compiling the study to regenerate the decisions and
verify that each earlier action on each refutation belongs to its
reported policy. [Proof ledger](records/compose/proofs.csv) ·
[Retention](records/compose/retention.csv)

## Organisation, compilation and distrust

What transfers from 48 OR 102? Keep the first filter fixed. Learn which
permutations can map one descriptor into the other. Restrict the second
search to the twelve compatible pairs, excluding the original. In this
restricted disjunction family, all three streams at 16,000 observations
selected pair 120, the same result as all 189 candidates. This is
**192,000 versus 3,024,000 candidate-position comparisons**, a factor of
15.75 in the inner loop. The offline experiment materialised the full
matrix to audit all arms. This ratio excludes feature construction,
learning the first filter and actual wall time.

The selected pair increased summed six-ply value by 71 on each fresh
population. Reapplying the first pair gained zero. Equal-width random
libraries reached the training optimum with positive transfer on both
tests in 7.42%, 7.42% and 4.69% of 256 draws. At 1,024 observations the
shortlist found pair 120 in two streams. At 4,096 it did so in three,
but missed one training optimum. Trying only the nearest compatible pair
still failed at 16,000 in all three streams. This mechanism was designed
**after** noticing the first discovery. This is within-task reuse, with a
much smaller candidate family than the original greedy search.
[Effort](records/compose/effort.csv) · [Promoted pairs](records/compose/promoted.csv)

Compiling the five-step plan to reuse its incident sets gave 40.88 and
38.00 µs per decision against 53.25 and 50.52 µs with recomputation,
on 3,000 boards in alternating order. Actions agreed. The additional
plan took 49 bytes as text, excluding the base scorer, operators,
dictionary and work buffers. Entry ran in 34–38 µs on this workload.
This is evidence for sharing intermediate execution, separate from
the reduction in candidate checks. [Cost](records/compose/cost.csv)

Removing step one from the final revision affected 2,004 fresh moves.
Keeping it helped 297 positions and hurt 42. One earlier benefit reversed
and 97 nonzero effects disappeared. The fifth step helped three and
hurt nine. On separate validation data, choosing among subsets with a
signed objective kept only the first three steps, where counting only
benefits kept all five. Suppressing the last two improved short-game
score by 0.0625 points on fresh and 0.0781 on shifted boards. This is
a global revision choice. We have not shown that the player can reliably
switch off a specific computation in each harmful context. The whole-game
comparison for step three also remains below entry.
[Deletions](records/compose/drop.csv) · [Subset fit](records/compose/suppress.csv)
· [Transfer](records/compose/select.csv)
