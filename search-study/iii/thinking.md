# When additional search pays

**A self-play estimate of benefit improved allocation on the familiar
solver panel. Its advantage over spending actual CPU time evenly remains
unproven.** Championship II stays unchanged.

## Method

Take 100 simulations of the frozen root mixture. Measure visit totals,
ranking margins, value estimates, changes at 10 and 30 simulations and
agreement with Direct. Save the same tree and continue to 1,000. In the
offline experiment the tree is advanced through checkpoints to compute
both counterfactuals. There is no retained tree across moves.

Train on three streams of 16,000 positions. For each distinct first
choice play one deterministic and five exploratory Direct continuations
to termination. Exploration substitutes a uniform move with probability
0.1. Share the random stream between choices. A win is one point and a
draw half. A separate 16,000-board stream chooses depth four or seven
for the pooled signed-benefit and trust regressions. Fit 32 extremely
randomised trees per model. The change and harm comparators use depth
seven. Features stop at simulation 100. See [fit](records/think/validation.csv)
and [frozen inputs and models](records/think/freeze.txt).

Disjoint six-ply opening families feed each prospective sample, modulo
reflection. They need not have disjoint later trajectories. Fresh roots
mostly use Direct after eight moves with one sixth random decisions.
Shifted roots use longer random openings and half random moves thereafter.
The external solver evaluates only the already locked choices and is
never queried in the training process. The public solver panel is familiar
from earlier studies, so fresh self-play remains the primary comparison.

## Same simulation count

Select 1,747 of 16,000 or 732 of 6,705 to extend. The even arm spends
198 or 199 with the remainder assigned randomly. Every method in this
table uses exactly the same number of simulations within a column.
Selection by signed benefit ranks a whole batch.

| Allocation | Fresh score | Shifted score | Public WDL accuracy |
|---|---:|---:|---:|
| Even | 54.326% | 59.422% | 91.93% |
| Random | 54.089% | 59.322% | 91.60% |
| Earlier instability | 54.090% | 59.454% | 92.05% |
| Likelihood of changing action | 54.340% | 59.560% | 92.24% |
| Narrow visit gap | 54.284% | 59.513% | 92.23% |
| Predicted signed benefit | **54.390%** | **59.669%** | **92.63%** |

Signed benefit less even allocation in percentage points, with 95%
intervals clustered by six-ply opening family, was **+0.064** [−0.072,
+0.199], **+0.247** [+0.117, +0.377] and **+0.701** [+0.334, +1.068].
The last interval does not handle all dependencies among related
positions. Shift and public results are secondary. A fixed cutoff from
validation continued only 186 examination boards and reached 92.01%.
The batch gain cannot be assumed in an online player. Simply reverting
to Direct when the learned trust estimate was positive gave −0.020
points versus 100 simulations on fresh and +0.013 on shifted roots.
Neither result was distinguishable from zero.
[Allocation data](records/think/allocation.csv)

Among 732 continued public boards the benefit estimator corrected
119 and spoiled 37 for a net 82 versus 43 for instability and 13 for
random. Thus 6,211/6,705 were correct. Of 50 regressions where the
initial three choices agreed, the 732 stable boards ranked highest for
harm contained 37. However those boards also contained 81 corrections.
Predicting damage is insufficient for deciding when to stop.
[Changes](records/think/risk.csv)

## Same processor budget

Group four sampled roots per family and eight families per block. Give
32 decisions a shared 96 ms CPU pool, charging the first 100 simulations,
ordering, selection, continuation and extraction. Continue all evenly
or four per block. Rotate execution order. Streams here use separate
clock families. Same continuation scoring, 64 paired blocks.

| Method | µs / decision | Mean simulations | Score |
|---|---:|---:|---:|
| Even | 3,009 | 1,411 | 55.63% |
| Random | 3,008 | 2,080 | 55.63% |
| Unstable | 3,008 | 1,573 | 55.40% |
| Benefit | 3,009 | 1,338 | 55.58% |

The paired change for benefit was −0.053 points [−0.571, +0.465].
This test uses more search than the 198-simulation experiment and
pools time across boards. Fast terminal revisits count as simulations.
No individual match-clock advantage follows from these data.
[Paired blocks](records/think/pool.csv) · [Decisions](records/think/pool.txt)

## Interventions on overthinking

For [2, 1, 4](../THINK.md), one-based, Championship II still switched
from 4 to 3 at simulation 282 and back at 8,338. At 1,000, omitting
evaluation yielded 5 and omitting the learned policy yielded 3. Neither
recovered the only winning move, 4. The conventional arm chose 4 at
100 and 3 at 1,000 on one stream. Additional search alone can overturn
a correct move even without learned signals.

Retrospectively condition on the 82 spoiled and 209 corrected decisions
in the frozen 100 to 1,000 comparison. With only the policy, 50 spoiled
decisions recovered but just 141 corrections survived. With only evaluation
the counts were 47 and 142. Applying the later prior throughout the tree
gave 34 and 175. These counts condition on a change under the reference
method. They cannot estimate aggregate strength or isolate all causes
of search error. [One-based example](records/think/example.csv) ·
[Interventions](records/think/replay.csv) ·
[Zero-based actions](records/think/exceptions.csv). In the latter two
files depth3, depth4 and depth7 are original engine mode identifiers
for every node, through depth two, and selective invocation respectively.
