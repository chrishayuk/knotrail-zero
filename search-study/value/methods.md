# How the three stages work

[Protocol](protocol.md) · [Reproduction](reproduce.md)

## Proposal and risks

The reference is the previously learned search-free stateless CONTINUITY
score. Take the top two legal actions in stable move order. Duplicate a
forced action. A changed policy can exchange the top two or leave the
original leader alone. Replacing the scorer and retraining the vocabulary
are outside this test.

Only the score margin and three existing score-head comparisons are
available before investigation. The 15 inputs are an intercept, a capped
median-scaled margin and its square, three binary votes, three vote by
margin products, three pairwise vote products and three training quartile
indicators. Ridge regression predicts three separate quantities.

* VALUE-001 estimates how often the leader receives fewer visits than the
  most visited action, including actions outside the pair.
* VALUE-002 estimates how often the runner-up receives strictly more
  visits than the leader.
* The cheap decision uses the estimated signed preference. A positive
  prediction exchanges the pair. Zero or negative retains the proposal.

The first two scores are unbounded ranking statistics. AUROC measures how
often they rank an actual positive above a negative with ties worth half.
They are measured and used as optional allocation baselines. They do not
dictate the main route. The main route predicts a more specific quantity.

## Investigation and judgement

VALUE-003 uses the [earlier bank search](../inquiry/learn_questions.py).
For each of four families, screen 3,840 proposed predicates on competing
visit preferences within margin and vote strata. Rank by agreement across
two separate halves of the acquisition block. Fit 24 terms by damped
residual updates among the leading 192. Each selected observation is a
bundle of those 24 paired contrasts. The families are candidate-local
conjunctions, gated global counts, first-hit lookups, and dependent
two-hit lookups. The executable vocabulary remains fixed. The route
chooses a family for the pair, with no per-instruction route choice.

In each family, refit the signed preference using the cheap inputs and
24 contrasts by ridge regression. Fit a threshold on the next block to
maximise signed gains for swaps. A threshold above the score range
permits retaining every proposal. The nojudge control fixes the threshold
at zero. It removes calibration while retaining the fitted score.

VALUE-004 privately executes all four alternatives on a third block.
For a gate with swap indicator A, cheap swap indicator B and signed
training preference Y, its marginal reward is Y times (A − B). This can
be negative even when the gate often chooses good moves. Fit four ridge
predictions of that reward using the cheap inputs alone. Penalties are
32 for decision fits and 96 for value fits, with intercept penalty 0.01.
The objective uses rollout preferences. Optimal outcomes and competitive
scores are separate tests of that proxy.

VALUE-005 always chooses the maximum estimated value in the route arm.
The decline arm buys only if this maximum is positive. Declining returns
the cheap decision, which can itself exchange the pair. Random admission
and margin admission are calibrated to the learned training admission
rate. Realised rates can differ online. Random controls use deterministic
pseudorandom functions of the pre-read margin bits and candidate IDs.
They require no information from the observation. The fixed quarter-budget
diagnosis ranks the whole panel before allocating reads. It cannot be
used online without a queue. Secondary matched controls preserve each
family's actual read count. Within each chosen family, they order by
margin or a random key instead of predicted value. Full-budget shuffling
assigns the same multiset of families to random positions.

## Consolidation and revision

VALUE-006 distils the decline player's binary decision, including its
abstentions, into 24 terms selected from the combined 96 by residual
fitting. The student sees no additional games or exact outcomes.
Calibration uses teacher decisions. Agreement on switches is more
informative than agreement on easy keeps. The student executes one
fixed bundle every time, so storage and investigation cost can diverge.

VALUE-007 changes the experience distribution. Evaluate each mixed-phase
bundle using the last 640 six-empty practice games per fit. Veto a bundle
if its signed gain over the cheap decision is nonpositive there. The
vetoed policy falls back to the cheap decision. The previous weights
and routing remain intact. This is a learned empirical reliability
check under distribution shift. It cannot establish reliability after
arbitrary graph edits.

## Evidence boundary

The three mixed streams contain 192 games per history from the earlier
UCT 512 self-play experiment. Use games 0–127 for fitting, 128–159 for
thresholds and 160–191 for returns. Exclude forced moves and positions
with four or fewer empty cells. Six-empty practice contains 3,840 separate
random games per history, split 2,560/640/640. Use four UCT 512 draws
for risk frequencies, with signed preference +1 or −1 only for unanimous
strict ordering and zero for any other case. Mixed streams use a single
visit distribution per position. The 6077 cases are outside fitting.
Do not interpret a difference between streams as a controlled effect of
search count or phase alone.

VALUE-008 separately fits the identical procedure to the archived Connect
Four UCT trajectories. Legal columns become landing squares on 480 frozen
Connect Four maps. First 80 games fit the readouts, next 24 calibrate,
next 24 learn values, final 64 assess per history. The pre-existing
proposal had access to the first 128. A secondary subset removes boards
already encountered under identity or reflection within that history.
No transfer of Othello coefficients and no new competitive championship.

## Execution and audit

In the tournament and paired audit, predetermined routes permit evaluation
of all arms in a shared cache. Only one selected bundle can affect a
routed decision. The online action function computes only the admitted
bundles. The audit compares the two paths for every held-out decision.
The common map of all predicate activations is still materialised.
Read budgets measure the incremental investigation on this map. Equal
reads do not imply identical processor time. CPU measurements include
child processes and batch overhead. They are additional to the common
map and proposal costs.

Numeric storage excluding shared code, the frozen player and board
scratch can be counted directly. One bundle has 24 instructions of seven
16-bit words, 24 coefficients, 15 cheap weights and a cut, or 656 bytes
at double precision. A compiled decision needs this and three margin
boundaries. The adaptive decision needs four bundles, three boundaries,
15 cheap decision weights and four sets of 15 value weights. The saved
JSON files also store diagnostic heads and controls.
