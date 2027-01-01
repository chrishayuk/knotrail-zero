# JUDGEMENT · When should Zero trust a familiar computation?

Othello, local research only. [Frozen protocol](protocol.md) · [Reproduction](reproduce.md) · [Previous CONTINUITY experiment](../continuity/README.md)

**We found both a judgement problem and a limit on what judgement can do.**
Suppressing two terms fixes one decision in game 6077. Doing so whenever they
fire together hurts more exact decisions than it helps on two other populations.
On a pair of related legal boards, even a perfect choice of weights over all
observed inputs cannot guarantee both wins.

## Two games, the same evidence, opposite winning moves

These are legal variations of the prefix leading into 6077. Both have two empty
squares. X is to move. The boards differ at G3, D4 and E4. Each sequence
starts at the initial position and includes the legal pass before this decision.

```text
   ABCDEFGH       ABCDEFGH
1  OOOOOOOX    1  OOOOOOOX
2  OOXOOOOX    2  OOXOOOOX
3  OXOXXXOX    3  OXOXXXXX
4  OXOXXXOX    4  OXOOOXOX
5  OXXXOXOX    5  OXXXOXOX
6  OOXXOXXX    6  OOXXOXXX
7  OOOOXXXX    7  OOOOXXXX
8  ..OXXXXX    8  ..OXXXXX
```

| Move | Left final margin | Right final margin |
|---|---:|---:|
| A8 | +2 | 0 |
| B8 | 0 | +2 |

The [move histories](results/counterexample.json) replay under two implementations.
All [254 signed term contributions](results/shared_terms.csv) agree exactly
between boards for each action. The six scores of every history, all context
inputs and all deployed readouts also agree. This is stronger than checking
for equal top moves. A deterministic player restricted to these observations
must give up at least one win. The full board retains the distinction.

These are **siblings of the original failure**. Among 42,662 distinct legal
boards obtained by reordering the last twelve actions while keeping A8 and
B8 legal, 51 shared the original history-1 inputs including the original.
None of those 51 strictly preferred A8 under exact play. The collision found
elsewhere in this family does not prove the original decision was impossible.
[Scope of the search](results/twins.csv)

### Where the missing distinction went

We enumerated the smaller ten-action family and grouped its 3,078 distinct
boards by what the player could observe. Both terms support A8 and neither
supports B8 throughout. Within each group, the smaller count of strict A8
and strict B8 preferences is an unavoidable number of errors. Tied outcomes
impose no constraint. No training is involved.

| Available observations | Distinct signatures | Groups in conflict | Minimum errors |
|---|---:|---:|---:|
| Joint firing on these actions | 1 | 1 | 194 |
| All three sets of context gates | 10 | 5 | 55 |
| All flags, scores and gates | 346 | 2 | 2 |
| Just the 160 base flags at legal moves | 23 | 12 | 82 |
| Same base tests counted over all 64 origins | 2,552 | 0 | 0 |

[Full input grouping](results/collisions.csv) · [Base masks at different origins](results/access.csv)

Even all eight rotated and reflected views left the example pair identical
on firing flags. [View test](results/views.csv) · [Flag capacity](results/view_capacity.csv)
Applying the existing masks at every cell, including occupied cells, exposed
14 distinct firings at E4, G4 and F6. Counts cancelled at E4 and F6. Two
counts still differed, for history 2 terms 13 and 15 at G4.
[Every difference](results/probes.csv)

This last intervention changes where a template is evaluated. It is an offline
observation test with much higher cost. More signatures can simply make lookup
easier. Zero minimum errors on this selected family establishes neither learned
generalisation nor a playing gain. Adding a board count to all move scores
would cancel in ranking. The next test should let such counts modulate
candidate-specific evidence, compare with equally costly extra local
observations, then qualify on wholly unrelated openings.

## Did Zero rediscover the exception?

**No.** The earlier USE history 1 takes A7, receives B7, then prefers A8 to
B8 by 0.35192. Removing either term alone leaves A8 ahead. Joint removal
reverses that ranking. All four new readouts in every history still play
A8 on the forced continuation. Some take a different first move. None
guarantees the root. The exact best worst-case margin is +14.
[Witness decisions](results/witness.csv) · [Complete margins](results/proof.csv)

The requested pair never made the 96-rule shortlist in the pair-based arms.
Its 1,917 training firings were spread over 574 of 576 games. The total visit
share minus predicted probability was positive in all three streams. The last
quarter alone had mixed signs. The pair is common and its joint activation
alone is weak evidence for an exception.
[Support](results/pair_support.csv) · [Fitted rules](results/rulebook.csv)

A follow-up compared every pair of positive base weights unique to the
leader relative to the runner-up in each frozen USE policy. We kept cases
where neither weight alone exceeds the gap but together they do. In 373
such training comparisons for the requested pair, visits favoured keeping
the leader 228 times, switching 117 times, and tied 28 times. The learner
could select one occupancy or leadership gate per pair with at least five
supporting games, a majority of favourable comparisons and positive aggregate
visit change. One stream selected a narrow gate for this pair when the
CONTINUITY scorer preferred another move. It never activated on the original
failure because that scorer also preferred A8. This test was motivated by
the observed failure and falls outside the primary comparison.
[All screened comparisons](results/pivotal.csv)

### Does suppressing joint support help elsewhere?

In a retrospective intervention we subtracted the two contributions from
USE history 1 **only on actions receiving both**. We evaluated every legal
alternative with perfect continuation, after fitting. Scores below count
changes in win, draw or loss. Equal outcomes can have different margins.

| Fresh panel | Decisions | Joint exposure | Changed | Better | Worse | Same outcome after change |
|---|---:|---:|---:|---:|---:|---:|
| Random late positions | 9,714 | 2,491 | 1,238 | 125 | 163 | 950 |
| Frozen player matches | 13,514 | 1,176 | 568 | 30 | 38 | 500 |

Restricting to the 536 and 318 minimal pair reversals gave 46 better vs
76 worse and 13 better vs 21 worse. Multiple rules can nominate the same
runner-up. The general follow-up selector is evaluated separately in the
pivotal-source and learned_minimal rows. No robust benefit emerged.
These are related positions, with descriptive counts per panel. The
suppression rows are identical across fits and must only be counted once.
[Random decisions](results/uniform-impact.csv) · [Match decisions](results/competitive-impact.csv)

## Matched search-free qualification

We froze twelve readouts at b3eb59c before generating the first openings.
Every arm scores a residual on the same frozen CONTINUITY board player.
The adjective additive describes the adjustment. The shared player already
contains interactions. Nothing in these experiments updates a source policy.

| Readout | Random starts | UCT starts | Pooled vs UCT 100 | Paired difference from additive, pp (95%) |
|---|---:|---:|---:|---:|
| Frozen | 71.79% | 64.24% | 68.01% | −0.37 [−2.02, +1.28] |
| Additive | 72.14% | 64.63% | 68.38% | 0 |
| Interactive | 73.48% | 65.97% | **69.73%** | +1.35 [−0.51, +3.20] |
| Conditional | 73.09% | 65.06% | 69.08% | +0.69 [−1.03, +2.42] |
| Arbitration | 71.57% | 63.63% | 67.60% | **−0.78 [−2.64, +1.08]** |

The primary arbitration test failed to establish an advantage. Interactive
beat frozen by 1.71 points [0.30, 3.13] in exploratory analysis and
outscored additive in each history. We selected that comparison for a new
512-opening replication with unchanged fits. The gain over additive shrank
to **+0.75 points [−0.93, +2.43]**, 68.34% versus 67.59%. The fits differed
by +2.78, −0.10 and −0.44 points. The uniform family tied. The UCT family
favoured interactions by 1.50 points [−0.98, +3.97]. The evidence does not
justify promoting a winner. [First panel](results/qualification.csv) ·
[Replication](results/replication.csv)

The first comparison contains 11,520 games and the second 6,144.
Each score counts wins plus half draws. We average both seats and three
fits per opening before computing normal 95% intervals across openings.
These do not quantify uncertainty across future training runs. The fits
use independent rollout streams and share the same underlying computations.
Families differ in start depth as well as move generation. Only the first
arbitration comparison was primary. Intervals are unadjusted.

### Strategy retention

On 768 independent four-empty roots, across three fitted players, 1,143
of 2,304 root and history combinations admit a perfect win. We took the
worst outcome over every legal defence, pass and tied own choice.

| Readout | Guaranteed wins | Retained | Gained | Lost |
|---|---:|---:|---:|---:|
| Frozen | 856 | 856 | 0 | 0 |
| Additive | 861 | 823 | 38 | 33 |
| Interactive | 873 | 818 | 55 | 38 |
| Conditional | 857 | 839 | 18 | 17 |
| Arbitration | 861 | 831 | 30 | 25 |

Gains are relative to the frozen reference, including possible recoveries.
No arm preserved every win. The interactive difference was +0.74 points
[−0.22, +1.70] across all roots with histories paired.
[Counts](results/retention.csv) · [Proof margins](results/proof.csv)

### How the comparison was controlled

Each fit saw 192 new games of UCT 512 self-play, with proof disabled.
The three fits together saw 33,305 decisions with alternatives. All arms in
each fit used identical visit distributions. They shared a screen over all
32,131 unordered pairs of 254 anonymised firing flags and 21 gate channels,
including singleton moments. The four dictionaries have different candidate
counts and therefore different selection multiplicity. We matched the shared
screen, 96 shortlisted candidates, 24 rule selections and executable shapes.
The stronger three adjustments use pair firings. Conditional rules require
a learned choice of phase or leadership gate. Arbitration adds signed support
for one of two disagreeing leaders. The gates are supplied. No identities
or board circumstances were highlighted to fitting.

The batched readout medians were 240, 243, 242 and 234 ns per board in
table order excluding frozen. These are CPU measurements of the adjustment
only, over shared precomputed inputs, 48 samples of ten batches of 2,253
positions per arm. We matched scoring operations, without imposing an exact
wall clock or a training-time limit. Direct inference has no search.
[Visit losses](results/training.csv) · [Rulebook](results/rulebook.csv)

**Recommendation.** Keep the current control. Test whether a learner can
select a few additional observation sites under a fixed execution budget.
The game 6077 family should be retired to regression checks. Use independently
generated games to measure both fixes and new errors. The twins establish a
real information bottleneck. Their selected origin prevents any estimate of
how common this bottleneck is in ordinary play.
