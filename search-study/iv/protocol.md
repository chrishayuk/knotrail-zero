# Zero IV · Othello selection pilot

Freeze the original move learner, its parameters and the rules adapter.
The older experiment contained one revision per run. Do not fabricate
generations by truncating a final policy. Record new chronological
revisions on six new streams (671101–106). Use the previous settings
for the rollout self-play teacher with 1,024 iterations per turn. Reveal
80, 160, 240 and 320 training games per stream. Reserve its last 64
as a common validation set for every round. The teacher is fixed,
so student choices cannot change the experience distribution.

At each generation take the last default policy and propose three
independent teach::revise calls, including its normal validation gate.
Retain the parent as a fourth option. Only the first child becomes the
default parent for the next generation. All selectors compare the same
alternatives. They cannot affect the next set of proposals. This measures
selection opportunity, not the trajectory of a self-revising selector.

* OTHELLO-001–003. Report learning curves, parent retention, the best
  observed sibling and the retrospective best historical player. These
  maxima over noisy scores are optimistic diagnostics.
* OTHELLO-004–006. Compare default, validation KL minimum, mean historical
  match points, and a linear quality predictor fit on the first three
  streams. Use features available at selection only. Train once and
  freeze before scoring the final three streams. Historical validation
  uses same-colour-paired starts against three frozen policies
  (s256/421023, s1024/421023, s1024/421082) and UCT 10, 24 pairs
  each. Maintain equal weights. Assess agreement with earlier corner
  choices and retention of game points externally. No location features
  in any selector. Use a separate fixed panel of uniform play for
  exposure-adjusted preference maps.
* OTHELLO-007. A separate observational study of ownership change.
  No learned property may enter a move policy or selector.
* OTHELLO-008. Primary comparison is the quality predictor minus
  default at generation four on histories 104–106. Use UCT 30 from
  128 fresh paired starts after 16 placements, disjoint up to the
  eight square symmetries from recorded experience and validation roots.
  Report the mean paired difference and conditional 95% interval over
  openings. Always show the three history effects. All other contrasts
  are exploratory. Keep initial and replication match panels separate.

No supervisor other than rollout search enters the learner. No changes
to either championship, the game engine, Othello strategy or public site.

## Lock before matches

Index the empty policy by 0, then three candidates per generation.
Use ridge regression (standardised inputs, penalty 10, unpenalised
intercept) with terms, teacher divergence, four validation point scores
and generation as features. Target mean UCT 30 points. Fit on all
nonempty candidate indices in the first panel. Break ties by order
(parent first). Evaluate selection within generation among the parent
and three siblings. The historical oracle includes all earlier siblings
and the empty reference. It selects by test mean, never per opening.
Measure gained and lost points against the parent on identical games.
Regard these as observed results, not guaranteed strategies.

Probe all policies on the same 512 uniform games at 671700, conditional
on having a choice. Show probability of choosing a square given it is
available minus probability under uniform choice on the same boards,
with ties split evenly. Include the empty policy at generation zero.
For persistence use a separate observation-only procedure. Inspect
whether any cell has zero subsequent changes on independently repeated
games with comparable exposure. Exclude late observations with fewer
than 16 turns remaining. Count one observation per game and occupied
square at the chosen snapshot. Never present these measurements as a
general proof of stability.

### Persistence observation channel

Supply the question "does this occupied location ever change colour
during the rest of this recorded game?" at a snapshot after 32 turns.
Use observed board states. Withhold the rules adapter's line and capture
logic from induction. The label is a research choice. Discovering the
question itself is outside this experiment. Test three independent
streams of 2,048 random games and a shared fresh 2,048-game panel.
Use seeds 672001–003 and 672004 respectively. Keep all roots with at
least 16 turns remaining. Mark any ownership change including a reversal
before the end.

Select every coordinate with 100 or more observations and zero changes.
Test a second vocabulary of one or two adjacent offset tests using
empty, same, different, outside, and same or different with link to
a first-stage selected site. Learn from the remaining sites only.
Require 50 training games per rule, zero observed changes and choose
the smallest covering subset greedily by additional observations,
breaking ties in enumeration order. Compare to the identical procedure
without links. Measure incremental coverage and every contradiction
on fresh games. Never feed these labels, rules or features to Zero.

## Native opponent preflight

The earlier runtime check compared decisions through 100 simulations.
Before charging a championship to this implementation, also compare the
seven root counts at 1,000 simulations on the first 32 Championship II
starts, then 10,000 on the first four. Test the exact drop-in hypothesis
by recording action and visit-vector equality. A single changed choice
or changed search distribution means the native player needs its own
runtime designation. Report total variation and whether the chosen
action changed. Use only released starts. Do not carry results across
runtimes. Keep the network outside the learner.

### Post-discovery check, before opening 672005

The first three fits each selected four coordinates and four single
links. Reuse the learned first link rule exactly once from its own
output. In parallel, allow the identical one- and two-predicate
miner to learn a second layer on the same training histories. Replace
the coordinate mask by the set of all sites already predicted on that
board. Report only incremental predictions and their contradictions
on a new 2,048-game stream, seed 672005, with the same inclusion rule.
Store the first refutation of blind reuse. This is an external diagnostic
of rule applicability, with no changes to playing policies.
