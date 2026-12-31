# Foundation 2 · first Direct challenge

Freeze the six Foundation 1 entries at 13310480. No competitive replacement
in this exploratory run. The official clock experiment is isolated. Its
paths, decisions and results may never be used by a learning process.

Train a fresh conditional policy per game and history. Start with no rules.
Test whether learned arbitration can improve a frozen search-free Direct
player. The two available proposals are Foundation Direct and an existing
independently fitted policy (Championship I Direct for Connect Four, VALUE
fit 0 for Othello). Both are search-free. The experiment learns the
arbitration graph from scratch. It inherits the two proposal models.
There is no change to Guided or Champion.

Use Python seeds 813000 through 813005 for the six separate teaching
histories (three per game, Connect Four first). Collect 192 discovery
and 128 private qualification disagreements per history. Sample random
legal prefixes in both games. No tactical labels. Estimate the outcome
of switching with paired continuations by each of the two policies
and four seeded random continuations. Use the existing Foundation
weights 2,2,1,1,1,1. The supplied observations describe progress, choice
count, locations, occupancy and nearby disc counts at the two proposals.
The learner selects thresholds, composition parents and votes.

Attempt ten offline revisions on this fixed evidence. Only the private
panel can admit a proposal. Retain a proposal for deployment in the
experimental policy only with full coverage, positive incremental gain
and zero gross loss on that panel. Keep rejected attempts. No tuning
against evaluation. Stop a history at exhaustion. Persist and reopen
between steps. Freeze all six new policies before independent assessment.

Use seeds 813100 and 813101 for separate assessment populations. Exclude
duplicates, Foundation competition openings, the Connect Four reserve
by prefix, and overlap among learning and assessment decision boards
under reflection or square symmetry. Measure each revision against
128 legal six-empty boards with two or more choices per game. A guarantee
means winning with this exact deterministic policy against every reply.
Track gains, losses, recoveries and identity across steps, including
the original guarantees. Keep exact evaluation outside learning.
Compare new policies with the unchanged player and unconditional second
proposal. Independent continuation evidence uses 256 new disagreements.
Play 64 new paired starts per game against Direct and UCT 100, six plies
in Connect Four and alternating eight and sixteen in Othello. Compare
common starts across the three histories. Use paired opening intervals,
report variation across histories separately and never multiply the
sample size by the number of fits.

Success requires sustained acquisitions with no independent losses,
and a positive paired strength result against Direct in every history.
Repeated refusals do not count. This pilot cannot promote a candidate
without the full competition gate including cost and browser checks.

## Exploratory addendum before generating any independent positions

Strict qualification refused all 49 attempts across the six training
histories. To distinguish vetoes from a lack of promising proposals, run
a second branch from each identical starting evidence set using Foundation
1's unchanged positive-net, complete-coverage qualification. Same ranking,
offer order, ten-attempt cap, private storage and fresh evaluation.
This comparison is motivated by the training outcome. Do not choose a
threshold, fit or model using the assessment results. Rejection of every
change fails cumulative acquisition. Report both branches.
