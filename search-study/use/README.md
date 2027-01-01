# Zero IV · Can a move scorer use what Zero has learned?

[Protocol](protocol.md) · [Reproduction](reproduce.md) · [Earlier persistence study](../persist/README.md)

The earlier player often predicted that a disc would keep its colour
and then had no way to use that prediction. We gave Zero a larger set of
ways to connect those predictions to its candidate moves. The persistence
programme and three parent players remained frozen. All research stayed
local. Neither the learned player nor any of its ablations searches at
inference.

## 1 · Opportunity in the old player

We replayed every original full-player game from the impact panel, including
the actual decisions and opponent randomness. In this comparison both
versions already propagate the older edge rules to convergence. They
differ in whether the newer table runs once or until convergence.

| What happened when extra discs were marked | Turns |
|---|---:|
| Outside every legal candidate's 3×3 input | 3,724 |
| Common score shift only | 0 |
| Relative scores moved, leaders unchanged | 848 |
| Set of tied leaders changed, played move unchanged | 65 |
| Played move changed under the same tie stream | 221 |
| Total | 4,858 |

The original 286 counted changes to the set of leaders. Only 4.55% of
these 4,858 turns changed the action. Among 78 actual switches with at
most eight empty squares, exhaustive play showed two improvements,
two deteriorations and 74 unchanged game values. The remaining switches
are unsolved here. An inaccessible prediction could still matter to a
different scorer.

We also followed both branches whenever these two players proposed
different moves, memoising by position and turn. The opponent recomputes
UCT 30 with the original turn seed on each resulting board. In 768 games
the full version scored 61.00%, one pass 61.33%, a hindsight choice at
the start 62.57% and a hindsight choice every turn 62.83%. Even a
clairvoyant switch gained only 1.82 percentage points over the full
player (paired 95% interval 0.88 to 2.76). It improved 16 game outcomes.
This ceiling applies to those two available actions and those seeded
opponents. It says nothing about the ceiling for a different scoring
function. [Mechanisms](results/bottleneck.csv) · [Oracle](results/oracle.csv)

## 2 · Learning to consume the predictions

Starting from the three historical 4-1 policies, each fit gets 96 games
of autonomous rollout UCT 512 visits and 32 more games for validation.
The three streams are independent. We skip forced moves. No final score,
oracle result or solver label goes into these fits. The existing learned
direction table runs on the current board starting with no marked cells.
Its output is a set of predicted persistent discs. None of the score
adjustments can inspect the next board.

We supplied eight relative offsets up to four cells away, symmetry
pooling, single tests, conjunctions and optional conditions on the
occupied fraction. The learner chooses which of 1,056 candidate terms
enter the score and fits signed contributions. The ordinary control can
use all 480 terms that require no prediction. All runs allow 48 scalar
updates with reuse. At each step the algorithm chooses a coordinate by
squared cross-entropy gradient divided by a regularised second moment.
It keeps the lowest validation loss, including the unchanged parent.

| History | Layout selected | Terms | Terms requiring marks | Primary gain over ordinary |
|---|---|---:|---:|---:|
| 1 | Conditional | 12 | 8 | +3.91 pp |
| 2 | Joint | 38 | 16 | +12.11 pp |
| 3 | Conditional | 44 | 19 | +3.13 pp |

Joint fitting considers all terms together. Late fusion restricts the
first 24 updates to ordinary inputs and the rest to predictions. The
conditional layout also allows an individual term to depend on the
board being above or below half or three quarters full. All three
histories selected a model with lower validation loss than ordinary
growth. The differences are small. The layout choices alone cannot
establish that conditional organisation is superior. We matched the
update cap and training observations. Candidate search, active terms,
execution work and model selection opportunities differ.
[Curves](results/curves.csv) · [Fits](results/fits.csv)

## 3 · Search-free play on 8×8

The primary fits were committed at ef66cb8 before playing. Results are
game points with draws worth half. Each opening is a random legal
16-placement prefix. Both colours and all three fitted players use the
same panel. Intervals are approximate 95% paired normal intervals on
opening means, conditional on the three fixed histories. They do not
quantify variation over future fits. Only the selected versus ordinary
comparison on the first panel is primary. Additional intervals are
descriptive, with no multiplicity correction.

| Primary UCT 30 panel of 128 openings | Score | Selected minus arm, pp |
|---|---:|---:|
| Unchanged entry | 45.77% | +31.25 |
| Ordinary growth | 70.64% | +6.38 [2.31, 10.45] |
| Selected, predictions erased | 51.24% | +25.78 [21.56, 30.00] |
| Selected, one pass from empty | 71.74% | +5.27 [1.93, 8.62] |
| Selected, repeated from empty | 77.02% | — |

Erasing all marks measures dependence under a distribution shift.
The ordinary refit is a stronger comparison for estimating how useful
the information is. The first history scored higher with one pass,
74.02% versus 71.29%. Repetition did not help every fit.
[Primary results](results/match.csv)

### Replication and stricter ablations

After the primary result we added the same optional occupancy gates
to ordinary growth. Validation picked the gated control in history 3.
The consumers were unchanged. We drew 192 more openings for UCT 30
and reused the first 96 against UCT 100. This replicates over opponents
and openings with the same fits. The two opponent panels overlap.

| Frozen player or input intervention | UCT 30 | UCT 100 |
|---|---:|---:|
| Previous impact scorer with all deductions | 58.46% | 40.89% |
| Ordinary growth with layout selection | 71.61% | 54.86% |
| New scorer with one step from empty | 67.66% | 54.60% |
| New scorer with older propagated edge marks only | 77.00% | 62.50% |
| New scorer with edge marks plus one table step | 77.47% | 63.72% |
| New scorer with table to convergence from empty | **77.60%** | **63.54%** |

The advantage over ordinary growth was **5.99 pp** [2.74, 9.24] at 30
and **8.68 pp** [4.56, 12.80] at 100. Every history improved in both
comparisons. History 2 contributed disproportionately. All three players
benefited from repetition starting from empty in this replication.

The older edge programme already repeats. With its predictions available,
the extra work buys little measured value. Compared with edges alone the
full programme gained 0.61 pp [−0.88, 2.10] and 1.04 pp [−1.03, 3.11].
Compared with edges plus one step the differences were 0.13 pp
[−0.93, 1.19] and −0.17 pp [−1.74, 1.39]. These intervals still admit
small effects. The old scorer used different training and inputs,
so its gap cannot be attributed to one architectural change.
[Replication](results/repeat.csv) · [Gated controls](results/control.csv)

## 4 · Did the original extra information reach the new scorer?

We applied the frozen consumers to the original 4,858 decisions. We
intervened on precisely the extra marks beyond edges plus one pass.
The full mask from an empty start agreed with the seeded closure on
all these boards. We have no proof of equivalence on arbitrary boards.

* Relative scores changed on 2,755 turns. Leaders changed on 379
  (7.80%) and 375 changes left no common leader. Just 66 overlapped
  with the original 286 changes.
* On 244 of those 379 turns, the new marks were outside every old
  scoring window. A learnt conjunction could now use the extra information.
* On the 2,103 turns with eight or fewer empty cells, 110 leader sets
  changed. Averaging equal leaders uniformly, perfect-continuation
  value improved four times and deteriorated twice. The other 104
  changes left value unchanged. Within the 1,636 remote cases there
  was one improvement and two deteriorations. No late-game finding
  here can settle how consequential the earlier decisions are.

[Exposure](results/readout.csv) · [Decision values](results/consequence.csv)
· [Two independently solved swings](results/swings.json)

### Three inspectable cases

In [6010](results/example.json), a B5 mark makes the learned rule
“opponent one cell away, persistent own disc two away along the same
axis” fire from B7 through B6. Two of the eight transforms match.
Its weight 0.2304244 shifts B7 by 0.0576061, enough to displace F8.
All seven moves are [winning](results/example-values.json) with perfect play.

In **6077**, X is Zero and the dots are empty. The player sees this
board after a pass. The archived game supplies the position. The
continuation below is a counterfactual with the new frozen scorer.

```text
    A B C D E F G H
 1  X O O O O O O X
 2  O O O O O O O X
 3  O O X O O O O X
 4  O O O X X X X X
 5  O O O O X O X X
 6  O O O O X O X X
 7  . . O O O X X X
 8  . . O O O O X X
```

Keeping the earlier predictions and adding **B4 alone** is sufficient
to demote B7 below A7. B7 loses and A7 wins under perfect play. All
marked discs stay with their owners in every legal continuation from
this board. Yet after A7 the opponent's only move is B7. Zero now chooses
A8 over the winning B8. The opponent plays B8 and wins 33–31. Neither
Zero decision involved a tie. Every possible initial move allows a
defeat if later moves use this frozen player.

In **6061** the smallest sufficient change adds D2 and E2 together.
The learner switches from H2, a theoretical win, to G2, a theoretical
draw. Restricting subsequent decisions to its own policy gives a draw
and a loss respectively against the strongest reply. H3 would preserve
a forced win even with the frozen continuation. These are retrospective
examples selected for illustration. The intervention tests which marks
are sufficient at the scorer input. Intermediate masked subsets need
not themselves be reachable execution states.

[Scores and minimal interventions](results/trace.json) · [Exact 6077 line](results/refutation.json)

## 5 · Transfer

Each frozen pair played both colours from 64 independently sampled
quarter-full boards per width. The opponent is its own ordinary growth
control from the primary experiment. We added the 8×8 comparison after
the two larger widths to check sensitivity to the opponent.

| Width | Games | Selected vs ordinary | 95% interval |
|---|---:|---:|---:|
| 8 | 384 | 52.08% | 47.45–56.71 |
| 10 | 384 | 50.00% | 45.17–54.83 |
| 12 | 384 | 51.17% | 46.53–55.81 |

No decisive advantage in these direct matches, even at the training
width. The rival and opening distribution differ from the UCT tests.
A size-specific failure cannot be inferred. Separately we solved every
legal move on 256 fresh random four-empty boards at each width. Among
positions where decisions mattered, point estimates favored the new
scorer over ordinary growth at every width, but none of the five paired
intervals excluded zero. The 20×20 gain versus a single pass of 5.32 pp
[1.33, 9.31] is exploratory, based on 47 consequential boards and one
of several comparisons. Whole games above 12×12 remain untested here.

[Direct matches](results/duel.csv) · [Exact diagnostic](results/late.csv)

## Interpretation and next experiment

Persistence predictions helped autonomous play against UCT. The current
results give much weaker support for the incremental value of the
deepest deductions or for a general competitive advantage. Execution
of a transferable programme, influence on a ranking and conversion
of a win are three separate endpoints.

Next, freeze the scorer and compare two consumers trained on the same
self-play budget. One predicts visit shares. The other predicts whether
the current policy can finish after each candidate and a range of
opponent replies. Track whole-game conversion on unseen histories and
paired direct opponents. Leave the exact labels and the examples here
out of training. In particular, count opportunities that disappear
on the very next decision, as in 6077.
