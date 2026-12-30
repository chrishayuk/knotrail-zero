# USE · Othello readout experiments

Start at 5a465fe. Preserve all historical results. No website, ARENA,
QLM or engine changes. Run at most two guarded single-thread jobs.

1. Reconstruct the 4,858 additional-mark decisions by the previous full
   player. Count whether any newly marked cell reaches a scoring input,
   changes a relative action score, changes the maximum set or changes
   the played action under identical tie randomness. Separately find
   an optimistic ceiling by choosing one-pass versus full at the start,
   then at every decision, against the same UCT 30 seeds. Follow all
   counterfactual continuations. Never use the winner to fit a policy.
   On positions with at most eight empties use exact game-outcome values
   to distinguish harmless from consequential disagreements.
2. New learner. Collect three independent streams of 128 UCT 512 rollout
   games, 96 fit and 32 validation, seeds 676101–103. Learn candidate
   score adjustments from visit distributions alone. Use the same frozen
   entry scores, a matched ordinary-input growth control and features
   receiving marks from the coordinate-free table. Compare late fusion,
   joint fitting and conditional application. Test the strongest validation
   layout per history with marks removed as a causal control.
3. Hold gameplay until fits and selection are frozen. Primary endpoint
   is paired whole-game points against UCT 30 on 128 fresh paired starts
   for the validation-selected consumer versus the plain growth control.
   Keep both colours and all histories. Report paired uncertainty over
   openings conditional on the trained models. Leave the exact solver
   and archived outcomes outside all learning.
4. Test identical fitted policies on different widths, at least 10 and
   12, with a separate opponent or controlled matched play. No learning
   on any larger board. Examine the cost and effects of using the extra
   information. Keep all negative comparisons.

Before playing, lock 16-placement openings 676301, randomness 676401,
history-specific fit files and plain, selected, erased, one-pass, entry arms.
Secondary transfer uses fresh legal 4-empty positions, 256 random paths per
width, plus paired direct play from random quarter-full 10 and 12 starts.
Use symmetric tie treatment for action accuracy and common turn seeds for play.

Follow-up after the UCT 30 primary panel, without changing selected models.
Use 192 fresh paired openings vs UCT 30 and first 96 of those vs UCT 100.
Compare with ordinary growth allowed to select gated or ungated fitting by
validation, frozen old impact player, edge propagation alone, edge plus
one witness step and unseeded one step. Compare the same new readout on
the archived additional-mark decisions. These checks address confounding
from phase gates and two different starting masks.
