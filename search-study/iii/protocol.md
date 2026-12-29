# Autonomous intelligence · protocol · 29 December 2026

Start 19:26 UTC on fa57fbe. End by 22:26 UTC. Championship II 61b2781
is the production reference. No production writes. Use one low priority
CPU process at a time for long runs. At most one additional worker for
verification. No GPU. Yield under competing load. Leave the reserve
unchanged. Use only identity keys from the existing exclusion generator.
No solver answers, opponent weights, privileged scorers or test rewards
in discovery, training or candidate selection.

## Allocation

Use deterministic prefixes of the frozen Guidance search. Reuse the first
100 simulations when extending. Features available by simulation 100 only.
Fit on terminal self-play results of intervening on the first action, keeping
the subsequent policy and random stream paired. Different actions can
converge to the same outcome. A tie carries zero signed benefit. Compare
predictions about *changes* with predictions about *improvements*. Use a
separate validation history. Test allocation on disjoint opening families and
the familiar 6,705 position assessment only after the model is fixed.
Primary work comparison spends exactly 100N + 900K simulations by continuing
K boards, with K/N close to 732/6705. Compare the earlier instability
heuristic, random, even distribution and learned rankings. Report actual
CPU separately. Primary fresh outcome is paired terminal utility difference
versus even distribution, with uncertainty by opening family. The fixed
100 and 1,000 anchors are outside this matched budget.

## Composition and revision

Discover predicates over previously acquired incidence and cell sets and
generic set operations. Learn selection from autonomous continuation
experience. No added tactical classifier, predefined strategy or Direct
search. Compare with the unchanged player. Measure transfer on separate
histories. Measure signed and positive-only admission, private removals
and later context effects. Compare libraries with and without execution
sharing on identical requirements. Keep successful and failed fits.

## Safeguards

Fresh opening families are split by six-ply position modulo reflection.
Disallow transpositions at measured roots across splits. Disclose if other
trajectories intersect. Validation can select a candidate. Qualification
cannot. Count complete wins only if every legal response was covered.
Report ambiguous cases separately. A change with zero observed losses
does not prove preservation. Generalisation claims require independent
evaluation. Prioritise mechanisms and replication over running a large
championship. Resource limits and exploratory adaptations go in the report.

## Additional comparison requested before launch · 19:31 UTC

Use clock families (independent of learning), both colours, same starts
and frozen external ARENA Guided. One sequential worker, resumable paired
blocks. Mechanism controls form a 2×2 within ordered search. With policy
keep Championship II's root mixture, eligibility, and learned interior
prior. Without it give all legal moves a uniform prior with no filtering.
Without evaluation replace nonterminal child predictions with zero and
keep the environment's terminal results. Retain the native one-step
expansion, backup and transpositions. The separate conventional arm
uses UCT with random rollouts. Championship I uses its original ordered
model without Zero III. Both releases run their original decision code.

Target 96 pairs each for matched 16 and 100 simulations and 25 ms.
The high-cost primary contrast is Championship II less conventional at
one CPU second per move. Target 24 paired openings, block by opening,
extend to 32 only if time permits. One-second games here are a pilot.
Stop at complete common openings by 22:12 UTC if load requires it.
Only schedule limits may affect sample size. Use identical process CPU
accounting with within-seat overrun carry and report actual usage. Audit
the one-second result against parity and the paired control difference.
The difference covers the whole algorithm, so use the factorial contrasts
to isolate policy and evaluation. No selection for deployment.

Separately evaluate all 1,024 recorded Championship II Direct games from
ply six. Use external WDL only in this post-match audit. Check inter-ply
consistency and replay both policies on both seats' boards. Separate the
first downgrade from the last crossing into a loss that was never returned.

## Frozen decisions before later tests

* Allocation regression uses 32 extremely randomised trees at depths four
  and seven with 48 examples per leaf minimum. Choose between them by
  signed terminal utility on validation only. Fit independent stream
  replications at depth seven. Use the identical pipeline for predicting
  move change, harm, and whether to revert to Direct. Report all controls.
  Each first action gets one deterministic and five exploratory (10%
  uniform) Direct continuations using paired streams. Evaluate on the same
  continuation law from fresh and shifted roots. This measures achievable
  performance under a specified policy, not perfect play.
* The independent native opponent uses Accelerate CPU matrix products,
  folded batch normalisation and the same ARENA checkpoint, exploration
  constant and backup in C++. Check all logits, direct actions, and 16/100
  search decisions before measuring it. Never import this opponent into a
  Zero learner. Predeclare 25 ms and the same first 96 clock openings.
* For recursive Direct discovery generate preferences separately by
  bounded self-play from the rules. At six plies value a terminal as the
  result, assign zero to all uncompleted games and propagate the best
  available outcome under alternatives at each turn. This is a short
  training game with unresolved alternatives tied, not an external solver.
  Freeze earlier eligibility and scores. At inference use board relations
  only. Test anchors, union of incident cells, exclusion of a candidate
  from the relation, reducing over groups and conjunction/disjunction.
  Search all occupancy descriptors without strategic names. Select on
  training and check on validation. Evaluate unseen data after freezing.
  Interventions can change score order on some positions without changing
  complete guarantees. Report both. Include controls from primitive counts
  alone, with and without negative evidence.

## Validation lock · 19:55 UTC

Before fresh relational or full-game comparisons, lock the common signed
first step (stream a) as primary. Its first two steps replicated in two
of three histories. Keep steps 1–5 from a, the primitive, unsigned,
conservative and individual operands as diagnostics. Compare H6 across
fresh and shifted roots. Compare complete wins among the first 384
verify roots at 24–28 stones with multiple eligible actions, before
observing any scores. Allow 4,096 player decisions per proof, report
unknowns and a concrete opposing line on disproof. Compare Direct to
ARENA Direct and UCT 100 over the first 128 final openings both ways.
This is a pilot. Use a no-knowledge and frozen comparison. Do not
claim success on the basis of reusing the public panel. No change
to Championship II.

## Organisation diagnostic

An exploratory follow-up prompted by the common first rule. The first
rule joins two elementary descriptors. Infer all permutations of descriptor
indices consistent with that pair. After applying that rule, compare
unary counts, all distinct pairs of counts, a uniformly chosen subset,
reusing the first pair verbatim and prioritising pairs consistent with
the learned permutation. Keep the operator and threshold of the earlier
rule. Rank the transferred library by descriptor distance, with index
tie breaks. Exclude the original pair from new searches. Score the
*next* rule over nested samples with transfer to other histories. This is
a retrospective test within an already explored language, so separately
test on disjoint fresh positions. Charge predicate comparisons and report
storage and execution timing separately. Matched random libraries sample
without replacement and use the same number of trials. Any signal here
requires confirmation on new problems.

## Matched CPU allocation and opponent runtime

After the simulated-work comparison, sample four roots per opening
family from the first 512 clock families. Group eight families per block,
allocate a common pool of 3 CPU milliseconds per position. Compare even
continuation against random, instability and estimated signed benefit.
All arms retain the first 100 simulations. Select four of each 32 for
additional search except in the even arm. Rotate arm order, include
ranking and prefix work in the clock, and report actual cost including
final move extraction and tree destruction. Evaluate the resulting action
by the original paired six continuations, wholly outside that clock.
Report uncertainty by block. This tests pooled allocation, not a
single-game clock. The clock panel is separate from learning.

Test dispatch against the independently validated native ARENA backend
at one CPU second on the first 24 paired starts, contingent on available
time. Report all complete pairs, use schedule only for truncation.

The first attempt at building the timing panel failed its input check
before measuring any arm. Three of 639 families supplied fewer than four
nonterminal sampled roots. Use the first 512 **eligible** families in
original order. An integer overflow warning in the standalone rule
deletion report prompted recomputing its net column with 64-bit sums.
The fitting objectives use array reductions with promoted accumulators.

## Extra power for the plain-search question · 21:12 UTC

Six-arm throughput is behind the planned sample size due to pauses
for other workloads. Before reading the six-arm scores, predefine an
optional extra comparison on clock indices 32 through 47 inclusive
(zero-based). This independent block compares only UCT and II. Run it
only after the native one-second dispatch and Othello intervention if
time remains. Same protocols, one CPU second per turn, both colours,
same two implementations and within-seat carry. Start no extra pair
after 22:06 UTC. Report the prespecified primary six-arm subset first,
the extension separately and the combined contrast as exploratory.
Never include a partial block of seats or unmatched opening. Use actual
opening as the unit. Include a two-sided exact paired sign test for
direction among unequal scores as a supplement to the mean and interval.

## Repository identity check

The Git reflog records a concurrent metadata rewrite named “remove
attribution lines” between the fifth and sixth study commits. The
following pairs had identical complete Git trees when checked locally.

| Reference | Initial commit | Rewritten commit | Tree |
|---|---|---|---|
| Championship I tag | e16ac22 | c7f5edf | e3e2c784dd4cb87cb7bd8b9b10f7f14b28e7ec15 |
| Championship II tag | 61b2781 | dec9d29 | 0492845cd4696db6a2bcee639f37778e4af8ee1d |
| Research base | fa57fbe | 0b47e0b | b455eadbe0c71dac7569b6ef3b2f3ce74a2c8e28 |
| In-flight study | a11d13d | a4fbc8d | 9a2b572f47005cffb03cd8fc2c363a47e1010c78 |

The port now verifies the Championship II tag's tree and compares
source bytes using the tree ID. The study did not change references
outside its own local branch. Remote tag state was not checked.

## Runtime follow-up after closing the main sample

Because the one-second UCT result was close to the frozen player,
add a clearly exploratory 25 ms UCT comparison against the native ARENA
implementation. Replay the same 96 openings twice including both seats,
using the same UCT seeds as the six-arm study. Start no new pair after
22:20 UTC. Keep this separate from the one-second question. A native
one-second UCT match of adequate size is outside the remaining budget.
