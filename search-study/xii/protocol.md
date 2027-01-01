# Zero XII · Computational authority

Base 20ce6d6. Local research only. No deployment, championship edits, teacher searches, new tactical features or solver feedback. Study two selected fixtures separately. Othello uses history 11 pre-lesson 8 with the first XI update (7,24) at −9488 integer units. Connect Four uses ROUTE seed 101 step 100 joint term index 176 with its archived coefficient. In both, the comparison incumbent has the disputed term off. Keep every other weight fixed. Reproduce archived on/off effects and use the old C4 contextual policy only for historical verification. Exclude all XI address panel roots and C4 ROUTE targets and disagreement rows under board symmetries from training, including continuation visits. No use of the reserved championship panels.

## Prospective comparisons

Use the same decision-level scalar for all legal moves, leaving the term available for observation even at authority zero. Only when off and on disagree can an intermediate scalar change the leader. No inference search. Inputs are generic summaries of phase, legal moves, activation and candidate scores. Competitor features also split the off score into two frozen parts (Othello base versus added terms, C4 first half versus remaining terms). These groupings are supplied. Use no coordinates or tactical labels as router inputs.

Train separately per game on three independent streams of 768 on/off disagreements from random legal paths. At most one per generated game. For each, compare both first actions followed by autonomous deterministic continuations with both players off and both players on. A second source uses four independent matched random continuation streams with the disputed choice followed by uniformly sampled legal actions. Outcomes include draws. Use no exact information. Fit shallow regression trees to paired outcome differences, depth at most three and at least 32 rows per leaf. Report fit variation. Pool the three fits' votes for binary decisions or mean their scalars for continuous decisions. Also report individual fits. This tests a shared procedure with game-specific reacquisition.

0. Off, no update.
1. Full original coefficient.
2. Global 25%, 50%, 75% controls. **Half** is the primary fixed control. Report all without retrospective selection.
3. Learned binary authority from ordinary inputs and paired policy outcomes.
4. Continuous authority using those leaf means. Map mean differences from [−1,+1] to [0,1] with zero at 0.5 authority after normalising scores to [0,1].
5. Binary including competitor features, same policy outcomes.
6. Binary including competitor features, independent random continuation consequences only. This is the primary learned contrast. Random continuations can be a poor proxy for strong play.

Freeze fits before fresh verification. Use 4,096 ordinary legal six-empty roots with multiple moves per game and 1,024 paired legal starts per game. Also collect 256 six-empty disagreement roots per game for conditional diagnosis where feasible. Keep enriched sets separate. Random legal paths conditioned on reaching the specified depth. Use independent seeds and exclude mirrored duplicates across samples. Compare direct paired points versus the off incumbent and count original win identities gained and lost by exhaustive fixed-policy continuation. Report descriptive 95% paired intervals by root or start, conditional on these fixtures. Separate root optimal choice from complete-policy guarantees. Diagnose collisions of opposite exact action preferences at different feature resolutions. Distinguish empirical separability from successful learning.

Strict success requires new guarantees without a loss and direct score lower 95% bound above 50%. Controlled success requires a positive net gain, losses at most 0.5% of initial guarantees and the same competitive criterion. Report raw counts and a 0.1%, 0.5%, 1% budget sensitivity. A stronger learned-control claim requires fewer losses than full, controlled success and a positive lower paired bound on score difference versus half. No selection by assessment. Check Othello transfer by freezing the H11 authority and applying it at the same coefficient on all 11 other predictive histories before lesson 8, using the same fresh assessment, with common ancestries stated. No claim of replicated independent discoveries.

Supply generic operators and branch controls only. Document intervention and provenance separately. Historical on/off fixtures are diagnostic. No new investigations based on held-out failures in this campaign.
