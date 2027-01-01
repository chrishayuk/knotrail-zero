# Zero IV · How far can a learned rule travel?

[Step through the 24 rounds to F14](trace.html) · [Protocol](protocol.md) · [Reproduction](reproduce.md) · [Previous study](../iv/README.md)

**The original programme failed literal transfer. A new computation learned
entirely on 8×8 boards transferred without coordinates or refitting.** On a
fresh 20×20 sample the new computation marked 33,702 of 44,937 permanent
discs. Every claim held against every legal continuation. The deepest
example took 24 rounds. Replaying the same frozen computation on 24,572
training snapshots took at most 11 rounds. Additional coverage did not give
a measurable improvement in the new 8×8 playing test.

[![Local Othello inference replay](preview.png)](trace.html)

## PERSIST-004 · The original test

Each of the three archived 8×8 programmes stored four coordinates, an
initial linking operation and a second rule. We used a variable-size
interpreter for those instructions. The original executable is limited to
64 cells. We compared literal x,y coordinates, the unchanged A1 source
alone and a new encoding of the four sites. The last version searches
single and paired outside-board observations pooled under the eight
symmetries of a square, fitting the original site mask on 8×8 only.
Several [descriptions](results/sites.json) fit equally well. We selected
the shortest and verified their predictions agreed on these sizes.

Here and below, a claim means one occupied disc on one board. Each size
uses 128 separately sampled legal games ending the observation with four
empty squares. Either side may then choose every legal move, including
passes. These are counts conditional on endgame positions. Counts in
different rows have different denominators. The table uses the third
original history, which had the broadest previous coverage.

| Width | Literal claims refuted | Relative sites, one extra pass | Five extra | Convergence | Blind repetition refuted |
|---|---:|---:|---:|---:|---:|
| 8 | 0 / 2,101 | 1,292 | 2,101 | 2,101 | 1,236 |
| 10 | 381 / 2,782 | 1,423 | 2,639 | 2,872 | 1,658 |
| 12 | 577 / 3,166 | 1,464 | 2,868 | 3,369 | 1,803 |
| 16 | 665 / 4,074 | 1,576 | 3,355 | 4,837 | 1,827 |
| 20 | 809 / 4,835 | 1,576 | 3,373 | 5,846 | 1,952 |

None of the relative-site or A1-only predictions failed under the learned
second rule in any history. The extra pass count starts after the first
links. Blind repetition instead reuses the first link on its own output.
The first three arms use the same learned offset predicates. See the
[complete comparison](results/transfer.csv), [legal reversals](results/faults.json)
and [tree counts](results/trees.csv).

**Targeted stress test.** A separate sampler biased placements to obtain a
long single-colour run on the first row with no same-colour anchor at the
other end. The 10, 12, 16 and 20 boards reached lengths 9, 11, 15 and 19.
All paths replay from the standard central four discs. On 20×20 the third
fit starting from A1 alone marked 3, 7 and 19 discs after one, five and
all useful extra rounds. See [the derivations](results/long.json).
This separates a transferable propagation rule from a fragile address.
These selected examples do not measure how often such runs occur.

## PERSIST-001–003 · What prevents a future ownership change?

For each occupied disc, observe its first subsequent ownership change.
Pair it with the new occupancy on that transition. The miner can group
any relative displacement by its signed direction, dividing by the greatest
common divisor. For every observed direction it records which states appeared
at each of the eight neighbouring offsets in the earlier snapshot. The states
are outside, empty, same or other owner, with optional marks distinguishing
previously predicted permanent neighbours.

At inference, an initially empty square is a possible witness to a future
change if its direction and all neighbouring categories pass the learned
table. If no witness survives, mark the disc. Marks can then inform the
next round. Absence of an observation can give a false conclusion. Both
the independent checks and the deliberately unsafe control matter here.

We supplied the prediction question, direction normalisation, neighbouring
categories, witness rejection logic, monotone feedback and schedule menu.
The learner saw no line definitions, move search, verifier outputs or
explicit permanent-disc rules. The environment generated games using the
actual rules. Its logic stayed outside fitting. The three streams each
provided 2,048 uniform games with snapshots at turns 16, 32, 44 and 52
where available. A single game can contribute several related observations.
Every fit retained the same [eight directions](results/directions.csv) and
the same full table when given earlier linked predictions.

On the **original 128 roots**, the third programme retained all 2,120
previously correct marks. The [2,881 remaining discs](results/missing.csv)
break down as follows.

| Distance to nearest edge | First new round | Later rounds | Still missed |
|---|---:|---:|---:|
| 0 | 90 | 0 | 106 |
| 1 | 877 | 129 | 402 |
| 2 | 452 | 106 | 419 |
| 3 | 93 | 22 | 185 |
| Total | 1,512 | 257 | 1,112 |

All three fits ended at **3,889 / 5,001**. The 1,769 additional marks for
the third programme include 1,679 interior discs. This is retrospective
analysis. On [512 fresh 8×8 roots](results/audit.csv), a traversal of
18,364 nodes and 5,604 terminal paths identified 20,004 permanent discs.

| Representation used for training | One round | Repeated | Refuted when repeated |
|---|---:|---:|---:|
| Plain neighbourhood | 9,809 | 9,809 | 0 |
| Four sites only | 10,972 | 30,664 | 10,660 |
| Previously learned links, third fit | 14,487 | 15,642 | 0 |

[All three histories](results/diagnostic.csv) reached the same 15,642
correct marks. This includes every prior mark. Persistence is a property
of the current discs. It does not guarantee eventual wins or lossless
strategy retention.

## PERSIST-005–007 and 009 · Learning when to reuse

**The site-only rule failed under feedback on every fresh board.** A site
mark in training could occur only at four coordinates. Treating later
inferences as that kind of mark introduced previously unseen contexts.
On one [recorded path](results/witnesses.json), C1 flipped after moves
F1 and B1. Move indices in these files are zero-based row-major.

After the diagnostic we used additional uniform games to ask whether
the learner could distinguish these cases from experience. We compared
one through five passes and convergence at turn 52, maximising observed
coverage subject to no changes, ties to fewer passes. All three fits chose
one pass with simple sites and convergence with richer links. The second
site-only pass alone incurred 1,344, 1,346 and 1,380 reversals. See the
[observed schedules](results/schedule.csv). This follow-up had access
only to new trajectories for selection. Its [rescore](results/selected.csv)
reuses the earlier panel, so an independent schedule replication remains open.

**Acquisition and execution costs differ.** On nested powers of two the
first exact matches to the final learned tables required 8 games for the
plain table, 256–1,024 for sites and 512–2,048 for links. The targets
differ in expressive power. The richer table took more evidence. There is
no demonstration here that prior links reduce end-to-end sample cost.
[Prefix results](results/costs.csv) exclude prior training.

Removing every initial mark **after training** produced the identical
final mask on all 512 positions. The empty start needed 2,872 productive
rounds summed over the panel versus 1,228–1,378 with the previous marks.
These counts exclude work to produce the starting marks. They cannot
establish a CPU improvement. The earlier computation supplied useful
learning context and an execution shortcut. Once the richer programme
was fitted, we could dispense with all board-specific starting addresses.

## Unchanged transfer of the new table

The following exploratory test uses that empty-start variant, the same
frozen table and a board-size-independent interpreter. The 8–20 first
samples reuse the transfer panel. The final row is a separate 20×20
confirmation with 128 further games, stream 674520. No fit used any
larger board. The observation budget is four empty squares in every
case, which makes larger boards proportionally fuller.

| Width | Permanent | One pass | Five | Twelve | Convergence | Max rounds |
|---|---:|---:|---:|---:|---:|---:|
| 8 | 4,990 | 2,427 | 3,691 | 3,905 | 3,905 | 10 |
| 10 | 8,892 | 4,667 | 6,158 | 6,653 | 6,654 | 13 |
| 12 | 13,787 | 7,757 | 9,286 | 10,013 | 10,024 | 16 |
| 16 | 27,343 | 16,979 | 18,703 | 19,840 | 20,012 | 17 |
| 20 | 44,778 | 29,872 | 31,592 | 32,875 | 33,471 | 21 |
| 20 fresh | 44,937 | 30,335 | 32,016 | 33,174 | 33,702 | 24 |

There were [zero refutations](results/wider.csv). Twelve passes match
the largest empty-start depth on the previous 512-root 8×8 examination.
The separate [training snapshot replay](results/depth.csv) reached 11.
The deepest fresh example, index 9, goes down column A from A1 to A19,
then diagonally to F14. With the board unchanged, independently removing
each preceding mark blocked the following conclusion in its original
round on all [23 tested steps](results/dependencies.json). Such a
one-round intervention does not show the mark is indispensable forever.

### Why the final table is safe

The external [checker](certify.py) tests the logical implication after
learning. In ordinary Othello a first flip must arise from a placement
along one of eight directions with a supporting disc on the far side.
The placement square must initially be empty. For every possible target
and placement on each tested size, the checker allows a superset of all
possible initial neighbouring categories. The neighbour toward the
placement must be empty if it is the placement itself. Otherwise no
already permanent disc there can be an interior disc of the flipping
segment. A permanent disc of the target's colour immediately on the
opposite side is also impossible, since it would have to flip or be
the opposite-colour endpoint. Unconstrained neighbours may take every
category consistent with the board boundary.

The full table accepts every such potential witness in the finite
enumeration. Therefore a genuine first flip cannot be rejected by this
table if existing marks are correct. Starting empty and applying induction
certifies the positive claims for the five tested geometries. The
[original-site proof](results/induction.csv) covers the other starting
configuration with relative sites. It does not apply to literal coordinates
on larger boards. The [table audit](results/checks.csv) for site-only input
assumes those marks remain confined to the four sites, so it covers the
first application only. All checks were excluded from the miner.

## PERSIST-008 · Playing strength

The [frozen-player qualification](results/strength.csv) contains 11,520
games on 128 new paired openings, both colours, three policy histories
and five arms per budget. Zero performed no inference search. The last
column removes repetition while preserving the convergence weights.
Scores count draws as half wins. Intervals are paired over openings after
averaging histories. They are conditional on these players, with no
adjustment for the three comparisons.

| Opponent | Entry | Occupancy | One pass fitted | Repeated | Repetition effect, 95% interval in pp |
|---|---:|---:|---:|---:|---:|
| UCT 30 | 47.20% | 55.27% | 56.05% | 58.98% | +1.76 [−0.83, +4.35] |
| UCT 100 | 28.71% | 38.74% | 36.59% | 41.28% | +3.45 [+1.23, +5.67] |
| UCT 300 | 18.23% | 26.82% | 24.61% | 26.63% | +1.89 [−0.54, +4.31] |

The old repeated model scored higher than the entry player throughout.
Only the UCT 100 repetition interval excludes zero. At UCT 300 the plain
occupancy control was marginally ahead.

A [separate exploratory comparison](results/impact.csv) added the new
table to the old masks. We refitted the same 27-weight adjustment using
identical rollout evidence and reproduced all old convergence weights
as a control. On a further 128 pairs against UCT 30, 2,304 games in all,
the prior model scored **61.39%**, the new model **61.00%** and its
single-step ablation **61.33%**. The new-minus-prior effect was −0.39 pp
[−2.74, +1.96]. The improvement in prediction has yet to improve play.

An [independent scoring interpreter](exposure.py) rechecked the new
model's 16,394 non-forced choices. Repetition added marks on 4,858
decisions but changed the set of top moves on only 286 (1.74%).
Removing repetition excluded the actual choice on 130 (0.79%).
Even with the entire new table disabled and the new weights retained,
only 451 top sets changed. This is limited behavioural leverage for the
current local scorer. [Counts by phase](results/exposure.csv) use successive
upper bounds on empty squares.

**Next test.** Freeze the table. Give the learner generic comparisons
between candidate-dependent changes in the marks, with a matched-cost
occupancy control. Measure how often the top move changes, then qualify
those changes on independent games. Keep successor simulation separate
from the Direct track. This addresses the gap between detecting permanence
and making a useful decision with that information.

## PERSIST-010 · Limited Connect Seven check

Only the [bounded set accumulator](loop.py) transfers here. We supplied a
new generator for repeatedly stepping by any constant displacement on
a board. Direction, stride and length were free. This is a strong spatial
bias. It neither transfers the Othello table nor invents the primitive.

On the original three censored Connect Seven histories the 42 generated
candidate shapes contained the correct seven-cell relation. At 2,048
games its minimum deletion supports were 99, 77 and 90. The original
threshold was 205. **Zero of three passed.** Expanding the original
fixed templates to seven cells (506,694 candidates) also yielded zero.
These arms matched evidence and the acceptance criterion, not compute.
See [the primary comparison](results/seven.csv).

An [exploratory relaxation](results/relax.csv) used absence alone.
One of three 32-game fits admitted eight spurious placements. At 128
games all recovered the four placements. On [new histories](results/variants.csv)
we kept only minimal absent shapes, including controls changing the
winning length on the same board. All three streams recovered exact
placements at 128 and 2,048 games in each of five settings. Positive
examples in the 7×4 length-seven action check were rare, just 11 among
76,975 legal placements on one common test set. The supplied language
and revised support criterion are essential qualifications.
