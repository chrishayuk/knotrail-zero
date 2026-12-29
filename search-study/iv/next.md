# After the first two layers

All experiments below were specified after the 672005 result. Keep
the 671101–106 players and their selection experiment frozen.

1. Test the existing programme from each history on 2,048 observations
   at turn 32 from stream 672006. Use 672005 as development. Compare
   stopping after one or two passes with repeatedly applying the second
   layer to its own accumulated output, adding only occupied cells, until
   nothing changes. Also repeat the first layer as a negative control.
   Select a budget on development by maximising incremental coverage
   subject to no reversals. Prefer a smaller finite cap if equal. This
   tests choosing from supplied iteration schedules. A learner never
   has to invent the loop primitive. Compare caps 0, 1, 2, 3 (counted
   after the initial link computation) and convergence.
2. A separate verifier will look for counterexamples for all rules.
   Enumerate every legal completion from 128 new snapshots at 56 occupied
   placements after the initial four, stream 672007. Verify permanent
   ownership on those bounded roots, with both players allowed any legal
   choices, including passes. Separately check whether the geometry
   of every learned clause rules out any first change under the flip
   rules. This verifier is unavailable to fitting and selection.
3. At nested prefixes of 64, 128, 256, 512, 1024 and 2048 games compare
   learning the first links with anchors transferred from another history,
   learning everything again, or using no links. Report successful recovery
   of the exhaustive sample's four first clauses, including identification
   of the original sites. Count the earlier investment separately. Also
   measure extra predictions and errors with transferred first links and
   a refitted second layer. Use 672006 for external assessment only.
4. On three independent additional streams (673101–103) obtain 64 games
   each from the original UCT teacher (512 simulations, 48 fitting games
   and 16 for validation). Train residual scores on frozen generation-four
   default policies 671104–106, paired in order with rule histories
   672001–003. Compare fixed entry, plain occupancy, initial discovered
   sites, first links, second layer and convergence. Each residual has
   the same 27 weights for occupancy at the nine offsets within radius
   one of a candidate, restricted to the respective active sites. Initial
   sites may be empty, extensions must be occupied. No simulated successor
   at inference. Use held-out teacher loss to choose a step within each
   arm. Use 128 fresh UCT 30 opening pairs common to all policies. Exclude
   training and prior match roots modulo square symmetries. Primary
   contrast is convergence versus frozen entry. Report convergence versus
   occupancy and the two-pass computation separately. Keep all outcomes.

## Additional replication after reading the 128-pair results

The full recursion arm scored 57.94% against 56.18% for ordinary
occupancy. Freeze the same weights and repeat on 512 new paired starts,
excluding every earlier panel. Primary comparison for this second
sample is closure against ordinary occupancy. Include a seventh arm
using the closure weights with the second predicate applied only once,
to isolate the contribution of iteration at execution. This tests
new openings conditional on the same fitted models. No reselection.
