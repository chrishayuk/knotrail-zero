# Zero IV · initial transfer protocol

First run the unmodified DISCOVER miner from examples/discover.rs, SHA-256
e6cc26cdf762c57f05aa4087b048ebd0ec1940a289cff0806ae4615b8e44d0ff.
The same compiled program also receives the original three Connect Four
histories. The Othello process sends only width 8, height 8 and the two
occupancy planes immediately before the final placement of each game.
Run 32, 128, 512 and 2,048 nested uniform-random games per seed (308001,
308002 and 308003). Neither the final action nor outcomes enter this miner.
Pass when the current player has no legal square, stop when neither
can play, and determine the result by final piece counts.

Measure surviving shape families and independently repeat in each
history. Inspect whether any selected family remains absent on 2,048
fresh unfinished boards (seed 308005). A shape is falsified by one
occurrence. Test whether completion after a placement indicates an actual
terminal victory. Report coverage even when the miner returns nothing.
No changes to the six-cell grammar, threshold or reflection group. Empty
output means no discovery within this language. This component alone
cannot produce a policy. The existing championship's scoring and filtering
code depends on seven columns and gravity, so do not silently replace
it and call that a transfer of the whole player.

Only after that baseline consider a separate generic experiment with
one identical learner on both games. Keep these claims separate.

## Unchanged policy learner · specified before transfer

The earlier core Zero learner accepts a rules adapter. Compile the existing
self-play, search, move-template induction, fit and revision functions in an
isolated crate. Remove only unused module declarations and supply the game
interface with a 64-element move buffer instead of 15. No strategy inputs.
Use the existing rollout teacher (64 simulations), one worker, 384 games
per independent history, seeds 421021–421023. Use the last 64 for the
existing validation gate. Forced turns have no policy choice. Skip them
in the loss. Keep the original Cfg::new(1) template grammar and optimiser.
This is Zero's earlier move learner, not a port of the released Guided tree.
Its incremental value update assumes that a move adds just one stone, so
do not use that update on an ownership-changing game.

Evaluate Direct against uniform random, the empty policy, and UCT 10,
30 and 100, both sides from 128 common distinct eight-placement starts.
Primary comparison is UCT 30. Retain all three fits. Report the range
and the average, grouping pairs by opening. Analyse location preferences
only after the fit. Run frozen policies with no simulations. Claims
about the entire game, a generic intelligence or external opponents do
not follow from this small comparison.

## Stronger evidence with the original learner

The 64-simulation baseline accepted 8, 0 and 0 terms on the three streams.
Raise the teacher to 256 and 1,024 simulations with the same three seed
IDs and game counts, holding every learner setting fixed. This changes
subsequent positions too. Preserve the common 128 starts and the UCT 30
primary. Keep the two empty policies. Do not cherry-pick seeds. Evaluation
uses a new selector only in later, clearly labelled interventions.

## Stage two · inspection of the frozen fits

After the stronger teachers, test whether ordering is doing the work.
On 256 new eight-placement starts, pair each of the nine fits with an
empty policy, using common random tie breaks for scored decisions.
Keep both colours and the original primary opponent. Repeat against
random. Also inspect all legal options on an independent 256 uniform
games. Compare the mean among *all* highest scoring actions against
the within-board mean among legal moves. Audit location, changed cell
counts, replies and passes after freezing. No post-move quantities
are available to the policy. Count forced moves separately and exclude
them from preferences. Marginal associations do not identify causal
rules. Do not tune the learner on these assessments.

For a second baseline diagnostic, rescore those same options after all
seven nonidentity symmetries of the square. The rules preserve the
transformation of an in-progress position and its mover, whereas a
template with directed offsets need not. Score equality of the entire
maximising set, separately where the original set is a strict subset
of legal actions. Empty policies are trivially invariant. Record the
first position where all three strongest-teacher fits independently
choose one unique common action with alternatives. Check each term
removal privately. Do not modify players, rotate training data or
average their predictions.

## Confirmation if the machine permits

The 1,024-simulation run crossed 50% on average against UCT 30 with
substantial variation. Repeat the unchanged learner on 421081–421083,
384 games each. Record all training and validation states at placement
16. Fresh starts use 16 random placements, neither colour passing,
with no overlap at the root with the recorded states, even after square
symmetries. Use 256 paired starts shared by the three fits. Draw ties
uniformly using the same keyed stream as an empty policy. The primary
measure is mean search-free points against UCT 30 and the paired
difference from the empty policy. Report seed scores, training progress,
time and number of terms. This changes the opening distribution. Include
a random opponent and UCT 100 for context. No selection on these games.

## Stage one results

The two existing learners answered different questions.

* The **absence miner** kept no rule. With 32 random games, 141,967 to
  394,054 shapes were absent depending on history. With 128 there were
  1,000 to 4,338. By 512, **every one of 13,019,541** same-colour shape
  families had occurred on a penultimate board in each history. The
  original frequency test selected zero families even in the small
  samples. On the independent set this empty detector could identify
  none of 1,366 winning placements. That is a negative result for this
  combination of observations and hypothesis language. It says little
  about legal transitions in general. [Input fingerprints](records/transfer/inputs.csv)
  and [counts](records/transfer/othello.csv).
* The earlier **move policy** learned to score candidate locations from
  relative occupancy masks, including its pre-existing off-board value.
  Only the adapter knows how to flip stones. The teacher is ordinary
  rollout search from both sides. The student fits its visit fractions.
  This tests a single distillation revision with no neural components
  and no lookahead when playing. Training from search generated by the
  game itself is a source of supervision.

| Simulations per teacher turn | Terms in streams 21, 22, 23 | Random | UCT 10 | UCT 30 | UCT 100 |
|---:|---|---:|---:|---:|---:|
| [64](records/transfer/strength.csv) | 8, 0, 0 | 55.92% | 27.15% | 14.65% | 3.65% |
| [256](records/transfer/s256/strength.csv) | 0, 8, 16 | 70.64% | 46.94% | 32.29% | 12.43% |
| [1,024](records/transfer/s1024/strength.csv) | 32, 40, 56 | 91.08% | 72.53% | 52.34% | 35.22% |

The 1,024-teacher results against UCT 30 were 36.72%, 54.88% and
65.43%. The interval for the average is 49.13–55.56%. The average
weights training histories equally, including all empty fits. Intervals
here and below quantify variation over paired openings conditional on
the fitted models. They cannot establish how a new training run will do.
The nine fits consumed 3,456 self-play games. Match scores count a win
as one point and a draw as half a point. These starts are independently
sampled. Training-state overlap was not checked for the first panel.

## Stage two results

An empty policy selects the first legal square in row order. That is a
stronger baseline than it sounds. With uniform random tie breaking on
the separate eight-placement panel, the empty policy scored 2.93% against
UCT 30. The three teacher budgets averaged 6.51%, 19.95% and **53.61%**
respectively. At 1,024 the individual scores were 40.33%, 56.84% and
63.67% and the conditional interval on their mean was 51.06–56.17%.
Against the empty policy, holding the opponent and random stream fixed,
the average uplift was 50.68 points (47.55 to 53.81). This panel and
the first differ in both starts and tie breaking, so the difference
between panels cannot be attributed to tie breaking alone.
[All results](records/transfer/ties.csv) · [Replays](records/transfer/ties.csv.gz)

On [14,849 decisions](records/transfer/probe.csv) with at least two moves
from 256 new uniformly played games, score every option. The statistics
below average over equally scoring winners, then over positions. They
include repeated early states. Intervals in the data cluster by game.

| Observation | Uniform choice | 421021 | 421022 | 421023 |
|---|---:|---:|---:|---:|
| Took a corner when also offered a non-corner, 5,524 decisions | 15.93% | 79.09% | 88.16% | 97.23% |
| Took a square next to a vacant corner when avoidable, 9,858 decisions | 21.78% | 6.26% | 3.08% | 2.46% |
| Opponent's mean reply count | 8.599 | 8.507 | 8.472 | 8.444 |
| Mean number flipped | 2.201 | 2.159 | 2.148 | 2.159 |
| Exact choice-set agreement over seven transformed views, conditional on narrowing options | undefined | 41.43% | 37.37% | 51.43% |

These are **behavioural preferences**. The probes cannot show whether
the learner represented mobility, edge stability or a general concept of
a corner. A small reduction in replies may be a side effect. The wide
directional differences leave substantial scope for testing symmetry
later. No augmented views entered acquisition. A second interpreter
reconstructed the Rust maximising sets from the policy texts in the
identity orientation, then applied transformed offsets to the same
legal choices. [Transformation counts](records/transfer/rotation.csv)

### An inspectable discovery

In [421021](records/transfer/s1024/421021.policy), line 2 adds **0.638**
when offsets in (row, column) order satisfy three tests. One row above
must be off the board, one row below must be empty or occupied by the
opponent, and two rows below and one column right must be off the board.
On the eight-by-eight grid the boundary tests alone isolate index 7.
The term fired on 1,401 legal candidates, all at that corner. Deleting
it changed 666 sets of top moves. Its presence raised corner choice on
470 boards and reduced it on zero, averaging 8.21 points across the
5,524 opportunities. Deleting all 11 terms spatially confined to one
square reduced corner preference from 79.09% to 44.21%.

The other two fits contained **zero** terms confined to one square.
For example, line 30 of [421023](records/transfer/s1024/421023.policy)
can fire at either 7 or 56. It fired on 3,150 candidates and changed
369 sets of top moves on removal. Its presence increased corner choices
on 185 positions. The fits have related behaviour with different
implementations. These interventions establish effects on decisions.
Their marginal effects cannot be added to infer total game value.

Of 14,849 choices, all three independently selected the same unique
move on 2,910. The [first example](records/transfer/example.json) is
game zero after twelve placements. With seven alternatives available,
all give square 7 the highest score. Removing any single term preserves
the choice on this board. See [spatial support](records/transfer/geography.csv),
[deletions](records/transfer/term_effects.csv) and [grouped removals](records/transfer/remove.csv).

## Independent confirmation and crossed panels

The second cohort acquired 40, 24 and 40 terms. The replica starts
passed the eight-way identity check against the 1,152 logged states and
each other. A separate grid implementation checked each transcript.
The average score against random was 81.51%, against UCT 30 it was
32.10% (29.94–34.26) and against UCT 100 it was 17.12%. Every fit
improved on an empty player, including 421082, which scored just 12.79%
against UCT 30. [Confirmation](records/transfer/confirmation.csv)

An exploratory crossed replay held the actions, seeds and legal
tie-break convention fixed for the observed arms, verifying each
original line, then filled in the missing cells.

| Paired UCT 30 openings | First three | Three replicas | Paired difference (pp) |
|---|---:|---:|---:|
| 256 after eight placements | 53.61% | 36.75% | 16.86 [13.52, 20.20] |
| 256 after sixteen placements | 49.54% | 32.10% | 17.45 [14.41, 20.49] |

Both cohorts scored around four points lower on the second panel.
The larger difference followed the trained policies. The start panels
also differ in stream, so this is not an isolated causal estimate of
opening length. Only the second cohort on its predeclared sixteen-stone
panel has a training-root exclusion check. [Cross](records/transfer/cross.csv)

A new 256-game probe at seed 421086 found the same direction of the
location preferences. Across 5,896 decisions offering both options, the
replicas chose a corner 98.04%, 61.65% and 92.85% of the time against
16.28% under uniform choice. Next to an empty corner, where the move
could be avoided, the comparable rates were 5.31%, 11.53%, 0.86% and
21.82%. [New preferences](records/transfer/replicate.csv)

## Follow-up intervention, specified before running

After observing the preference and the first three fits' support sets,
test how much they matter competitively. An external auditor identifies
terms whose geometric support is nonempty and confined to the four
extreme squares. It supplies only lists of term indices to the private
deletion study. No test for board location during play. No refitting.
Compare every intact fit with removal of this block, retention of only
this block and 16 uniformly chosen same-size deletions. Freeze all six
1,024-teacher fits. Reuse the first 128 sixteen-placement pairs against
UCT 30 to ensure exact replay of every intact arm. The test is diagnostic
and the earlier panel is already known. The important contrast is the
loss in match points beyond equal-size random deletion. Weight, coverage
and correlations can differ. No conclusion about the uniquely correct
concept follows.

### What those terms did in complete games

Each of the six policies contained 12–16 terms restricted to corner
locations, out of 24–56 accepted terms. The external audit generated
four sets of private policies. We checked the 1,536 intact game replays
against the earlier transcripts. All 29,184 intervention and replay
games were independently scored. No ablated policy informed training.

| Condition | Mean score against UCT 30 |
|---|---:|
| Intact | 41.57% |
| Delete corner-confined terms | 29.98% |
| Keep only those terms | 12.43% |
| Delete the same number of random terms | 33.89% |

Removing the restricted terms cost 11.59 points [8.71, 14.47], with
a negative observed change in each fit. The extra cost beyond random
deletion was 3.91 points [1.61, 6.21]. **One fit drives most of this
last difference.** Omit 421023 and it falls to 0.75 [−1.62, 3.11].
On the replication cohort alone it was 1.18 [−1.67, 4.02]. All these
intervals condition on the policies and deletion samples. We can say
that learned location terms affected play. A universally superior
partition, a symbolic understanding of corners and an advantage over
UCT 30 across histories remain unestablished.
[Term lists](records/transfer/block.csv) ·
[Effects](records/transfer/removal.csv) ·
[Sensitivity](records/transfer/sensitivity.csv) ·
[Games](records/transfer/removal.csv.gz)

## Decision for Zero IV

Keep this as the baseline. Discovery by absence failed. Learning from
the original visit evidence yielded repeatable preferences and an
advantage over random play with no inference simulations. The sample
does not support reliable search superiority. The whole Championship II
stack remains Connect Four specific. This is transfer of the same
algorithms from scratch, with no weights carried between games.

Next cross the six experience streams with independent optimiser seeds
under the existing validation gate. Then isolate how often the observed
location preference generalises to other orientations, using controlled
sharing only after these unchanged baselines. Leave relational iteration,
Connect Seven, Go and chess for subsequent phases.

## Additional assessment of reply counts

The first probes showed slightly fewer legal replies on average after
a top move. Before examining conditional scores, specify an exploratory
matched comparison on both existing decision panels. For each selected
action, compare it to a uniform draw from legal actions on the same board
that share its distance to the nearest horizontal and vertical edges
(up to swapping axes), and its adjacency to an empty corner. Further
match on number of pieces flipped. Use all equally best actions with
their tie probabilities. A singleton class contributes zero contrast.
Report the fraction with alternatives and the mean residual in reply
count. A check for passes and a split by placement number are secondary.
These annotations are available to the external assessor only.

## Exploratory crossed refit

Time permitting, isolate training experience and optimiser randomness
on the two histories with the most extreme UCT 30 scores on the shared
sixteen-placement panel. Choose 421023 and 421082 on the basis of those
scores. Regenerate the lessons using the original 1,024-rollout histories,
require exact reproduction of the original policy and training trace,
and exchange the two learner seeds. This changes only the randomness in
the existing revision function. Replay both refits on all 256 pairs at
16 placements using the same tie and UCT streams as the originals.
This comparison is deliberately conditioned on extremes. It can
demonstrate sensitivity but cannot estimate typical variance.

### Can location account for the reduction?

All six policies selected moves that left 0.058–0.155 fewer replies
than uniform choice, averaged over the original games. When alternatives
shared the same spatial class, differences ranged from −0.018 to +0.047.
Only two of six pointed towards fewer replies. With flip counts matched
too, the differences ranged from −0.0040 to +0.0057. Changes in the
probability of forcing a pass were then below 0.011 percentage points
in magnitude in all six fits, with all six intervals spanning zero.

Only 47–57% of selected probability mass had another move in the
same location class. The additional flip criterion brought this to
21–26%. These whole-panel averages shrink mechanically when matched
alternatives disappear. Even dividing by the mass with alternatives,
the full-match residuals range from about −0.019 to +0.027 replies.
The data support positional preferences. They give little reason to
claim an independent strategy of restricting replies. Spatial
conditioning might also remove a genuine route by which a player
restricts replies. [Conditional audit](records/transfer/matched.csv)
· [Calculation](matched.py). Intervals cluster by game.

### Testing whether a favourable learning seed travels

After the two extremes, test the same two learner seeds on the other
four recorded histories. Hypothesis from the swap is that 421023 beats
421082. Use a new set of 128 paired sixteen-placement roots excluding
all six histories' observed roots, the existing sixteen-placement panel
and all of their symmetries. Use stream 421097 for the new roots.
Report every history separately, keeping the two selected histories
out of the primary average. The histories have already been inspected
under their original learner seeds. A benefit from a particular seed
cannot be assumed to apply to new samples.

The original pair differed by 52.05 points against UCT 30. Swapping
the learning seeds reduced the difference to −1.17 [−7.04, +4.69].
For a given set of experience, 421023 improved the score over 421082 by
13.57 points [7.82, 19.33] on the first history and 39.65 [34.69, 44.61]
on the second. The original seed controls both experience and the
randomised procedures within the learner, including the search for
templates and the order for fitting weights. This intervention isolates
those two sources of randomness from each other. It does not separate
the learner's internal procedures.

| Experience | Learning seed 421023 | Learning seed 421082 |
|---|---:|---:|
| 421023 | 64.84%, 56 terms | 51.27%, 56 terms |
| 421082 | 52.44%, 40 terms | 12.79%, 24 terms |

[Refits](records/transfer/refit.csv) · [Effects](records/transfer/refit_effects.csv)
· [Games](records/transfer/refit.csv.gz)

### Inspecting a changed move

Open the [local interactive replay](term-view.html) in a browser. The
first position where removal of term 2 replaces one unique choice with
another occurs in probe game 3 after 45 placements. H1 scores 0.8864
against A1's 0.5458. Without term 2, H1 scores only 0.2484. Both
choices are corners. This example shows the influence of one term
within a policy. The grouped intervention above tests game outcomes.
[Recorded options and contributions](records/transfer/intervention.json)
· [Independent interpreter](inspect_terms.py)

### Results on fresh positions

The pair of selected histories again favoured learning seed 421023,
this time by 26.37 points [21.15, 31.59]. On the **other four histories**
the same seed averaged 45.56% against 48.29% for 421082, a difference
of **−2.73 points** [−6.46, +0.99]. The four differences were +23.05,
−20.70, −7.81 and −5.47. The seed that looked consistently superior
on the extremes outscored the alternative on just one other history.
Intervals are conditional on these fits. Four histories do not estimate
the general distribution of revision quality.

We generated a provisional replay while the last training-root list
was regenerating. The final run checked exclusions for all 2,304
training and validation roots before scoring 3,072 games. The
preliminary and final transcripts matched. [Scores](records/transfer/generalise.csv)
· [Replays](records/transfer/generalise.csv.gz)

This leaves a concrete next test. Hold experience fixed, draw multiple
independent revisions, then compare selection by validation loss with
selection by paired game outcomes on a separate validation panel. Keep
the current vocabulary fixed and evaluate on new histories. Report the
cost of producing rejected revisions as well as accepted ones.
