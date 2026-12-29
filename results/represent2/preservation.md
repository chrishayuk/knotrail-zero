# REPRESENT-020 · From generic game outcomes to safe changes

Motivation after primary assessment, before any eight-ply matches. With identical lookup weights the two inferred early-return predicates preserved 676/676 complete strategies and added 62. In 59 the opening decision was unchanged. The two autonomous histories did not learn these predicates using the strict criterion on search visits. This motivates a new independent acquisition test. The experiment design is informed by the privileged diagnostic. Its automatic discovery and training inputs must remain independent.

## Fit separate short-horizon educators

On each of the two original Guided self-play streams start from its independently mined geometry and a blank rule list. Use the exact same rule induction program and zero empirical contradictions. Supply outcomes from playing out every legal continuation to a fixed horizon of 1, 2, 3 or 4 plies. Back up terminal payoffs by ordinary negamax. Value unfinished games at zero. Supply all tied best actions, skipping rows with no preference. Use no nonterminal evaluation, tactical classification, solver, diagnostic weights or examples borrowed from the privileged policy. Apply the unchanged filter and reflection duplication. Include raw observations as a negative control. Short-horizon exploration is training only. No export.

## Evaluate

Test all four programs on their respective frozen 768-game student. Deduplicate exact program identities before scoring. The primary supplemental estimate is the mean effect across all eight runs compared with the two original students, equally weighted by history and horizon, paired by opening. Score against ARENA Direct on the 512 new eight-ply starts. Reuse the original bounded proofs and fresh decisions only as descriptive follow-up. Record all failures and whether changes occur on the first or a subsequent decision. Keep inspection of the solver-trained predicates and their logical consequences entirely separate from acquisition.

Check for a possible stronger guarantee. An independent reader can recover the learned masks, their reflections, assigned fields and categorical predicate values. If the complete rule ordering coincides with a logically sufficient game condition, give the proof and its scope. This is retrospective interpretation only. No validation code or conditions may enter a learner.
