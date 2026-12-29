# REPRESENT-029 · Wrong recommendations or missing alternatives?

This is an exploratory privileged intervention, downstream of all player freezes. The autonomous fits have different training positions from the supervised fits. Isolate the evidence on the original 35,691 consequential positions by constructing three labels for every position.

1. Top. Keep the actual archived Guided 512 choice as the only positive.
2. Corrected. Keep that recommendation if optimal, otherwise replace it by the most visited optimal move. Break ties by smaller column before mirroring.
3. Set. Use every optimal move as in the original privileged compact fit.

Keep the same game order, reflected examples, legal actions, board weight, learned relationships, greedy 256 four-input mixed tables, seed, scoring mode and readout stage. Measure both with and without exactly the same frozen two-predicate prefix. Check the archived set model by reuse. Do not alter or refit any competitive player. **Even the top condition is privileged** because another system has identified which positions are consequential. It is not an autonomous transfer result.

Report label changes, paired results against ARENA Direct from the original six-ply starts, fresh and public accuracy and complete guarantees. The question is whether a single perfect recommendation transfers as well as knowledge of all acceptable choices under this objective. Changing action sets changes the number and distribution of preference comparisons despite identical per-board weight.
