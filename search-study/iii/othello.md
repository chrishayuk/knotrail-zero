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
