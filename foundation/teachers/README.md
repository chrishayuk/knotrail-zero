# What survives when Zero stops searching?

**The existing teacher beat ARENA Direct. Its search-free student did not.** The depth-12 player won the most points. The existing ten-ply recipe produced the nominated student. No promotion or video change.

[Interactive example](Runner.html) · [Executable notebook](Teacher.ipynb) · [Raw estimates](results/summary.json) · [Matched decisions](results/paths.json) · [Reproduction](RUN.md)

## First test the teachers

Same 256 fresh six-stone openings, both colours, 512 games per row. The neural player chose its highest-scoring legal move with zero simulations. All teachers below used search. The baseline student was frozen build zero from the previous campaign. Scores include half credit for draws. Intervals are nominal two-sided t intervals across paired openings.

| Zero player | W / D / L | Score [95%] | Historical optimal actions |
|---|---:|---:|---:|
| Frozen Direct | 209 / 31 / 272 | 43.85 [40.24, 47.45] | 92.10% |
| Existing teacher, 10 plies | 266 / 38 / 208 | **55.66 [52.38, 58.95]** | 93.94% |
| Deeper teacher, 12 plies | 293 / 35 / 184 | **60.64 [57.23, 64.06]** | 94.17% |
| Three perturbed searches | 271 / 31 / 210 | 55.96 [52.68, 59.23] | 93.83% |
| Foundation 1 Guided, 256 simulations | 205 / 39 / 268 | 43.85 [40.38, 47.31] | 92.16% |
| Guided with a depth-12 veto | 260 / 43 / 209 | 54.98 [51.44, 58.52] | 94.45% |
| Guided, 4,096 simulations, exploratory | 259 / 49 / 204 | 55.37 [52.01, 58.73] | 93.75% |

The existing teacher cleared the registered primary threshold. Depth 12 gained 4.98 points [1.24, 8.72] over depth 10. Averaging three separately seeded ten-ply searches with bounded leaf perturbations gained 0.29 [−3.01, 3.59]. They share the heuristic. The hybrid accepts Guided 256 if within 24 heuristic units of the depth-12 lead. Guided gained 11.52 points [7.38, 15.66] with more visits in the follow-up. Only the primary test was confirmatory. Work differed across teachers. None of these tests replicates the one-second championship.

The archived Pascal Pons examination grades the best attainable win, draw or loss on 6,705 identical states. ARENA Direct got 89.87%. The combined teacher led this diagnostic but finished below the deeper teacher in complete games. The archive includes related positions and historical training overlap. It is useful for diagnosis only. [Protocol](PLAN.md) · [Scale follow-up](EXTRA.md)

## Can students acquire the advantage?

Every new student has 220 trees of depth at most six over the same 188 supplied observations. All students played from individually pinned structural Core graphs with Learn research-only grants. The role called old in the reused graph schema holds the new forest. There is one forest per player, plus the structural Foundation 1 fallback. No blending, book, simulations, recursive game search, solver evidence or neural supervision. Frozen historical Guided supplied teaching judgements through a read-only adapter.

Six random seeds generated separate sequences of exploratory self-play with the frozen Direct player. Generation starts after six stones. This trial does not test earlier openings. History seeds differ but they share the generator and may reach common positions. Within each pool positions are unique up to reflection. Even six-stone groups feed teaching, odd groups feed evaluation. Transpositions and remote ancestors can overlap.

| Teacher | Mean positions per fit | CPU seconds per fit | Student vs F1 on development | Solver diagnostic |
|---|---:|---:|---:|---:|
| Guided 256 with selective rechecks | 3,072 | 15.59 | 53.81% | 90.74% |
| Ten plies, identical inputs | 3,072 | 10.17 | 60.04% | 91.84% |
| Ten plies, budgeted | 5,205 | 13.82 | **61.34%** | 92.07% |
| Twelve plies, budgeted | 3,029 | 15.62 | 59.78% | 91.92% |
| Guided 4,096, exploratory | 512 | 11.08 | 52.57% | 90.32% |
| Ten plies, same 512 inputs | 512 | 1.59 | 55.06% | 90.53% |

CPU includes generating labels and fitting. The same-input ten-ply control reuses a prefix charged at its standalone cost. Shared position generation, graph installation, historical training and evaluation are excluded. Block calibration underspent the Guided budget by about 11% for depth 10. Depth 12 matched it closely. The identical-input comparison favoured depth 10 over Guided by 6.23 points [5.04, 7.43] across histories on the fixed development set. The supplementary comparison favoured depth 10 by 2.49 [0.50, 4.48]. These intervals condition on development openings. The students had considerably less evidence than the previous 16,384-position challenger. Teacher strength, target construction, position count and distillation efficiency remain distinct issues.

### What humans supplied

The game, masks, heuristic search, teacher variants, exploration rate, feature vocabulary, target formula, tree learner, fixed guards, 0.05 fallback and nomination rule were supplied. Learning selects split variables, thresholds, branch structures and contributions. Learn records evidence ancestry and grants separate promotion of teaching evidence and private execution of students. The actual training and interpretation remain Zero code. Historical lineage is marked incomplete. Model text is temporary training output or a compiled derivative, with no independent runtime authority.

Guided examined 102,078 admissible alternatives across 18,432 training boards. Every alternative with fewer than eight combined visits received a dedicated 24-simulation child search (38,833). Close visits or disagreement with Direct triggered 8,457 fresh reflected searches. These deterministic reruns are correlated. The label combines relative visits, reward and teacher votes. Moves within 0.05 of the best target receive equal credit. Approaches are given in [training design](DISTIL.md), [implementation](distil.py) and [supplement](STRONG.md).

On 776 archived, nontrivial middle-game cases with odd origins, the original 256-visit decision got 640 right. The softened label with centre-first tie resolution got 646. Guided 4,096 and its softened label each got 662. On 311 uncertain cases, three separately seeded ten-ply rechecks averaged at the root corrected 56 choices and damaged 26 relative to Guided 256. Plain depth 10 got 257 right against 260 for the rechecks. This secondary diagnostic did not teach any student.

## Qualification

The budgeted ten-ply arm won development nomination against F1. On 128 fresh pairs, its six-fit mean beat F1 with 60.55% [56.93, 64.16] and scored 50.65% [47.95, 53.35] against frozen Direct. This cleared the point gate. The latter comparison does not establish superiority.

On a new 256-pair ARENA Direct screen, the nominated procedure scored **44.66% [41.98, 47.34]**. The designated build scored **45.51% [41.95, 49.06]**. Frozen Direct scored 43.26% on these starts. The paired change was +1.40 points [−1.57, +4.37]. No fit reached 50%. No student confirmation was attempted. The initial teacher and final student screens have different openings.

Opening capacity now matters. Exhaustive enumeration yields 8,231 six-stone board groups up to reflection, 4,160 in the odd partition. Known exclusions left 1,247 before this campaign, 991 after the teachers, 863 after the internal test and **607** after the external screen. Future two-panel confirmation needs a new sampling design before selecting another candidate. The original two panels were never drawn. Disjointness at six stones cannot be satisfied by varying random seeds alone.

## Where did the teacher's advantage disappear?

On **5,946 actual decisions** of frozen Direct against ARENA, the ten-ply teacher corrected 198 errors and introduced 116. Depth 12 corrected 218 and introduced 101. The depth-12 students corrected 64.67 and introduced 77.83 on average. These are counterfactual decisions on fixed states. They cannot establish game outcomes after the first divergence.

Of the **218** opportunities where the original missed the best outcome and depth 12 found it, the mean depth-12 student ranked an optimal action first on 65.50, second only on 99.83, and outside the first two on 52.67. The tactical guard left 65.50. Deferring to F1 lost 24.17 and recovered 7.33, leaving **48.67 of 218 (22.3%)**. Only 38 matched the teacher's exact move. Removing fallback wholesale would be risky. Across all 5,946 turns it raised mean correct choices from 5,534 to 5,547.83. [Stage counts](results/mechanism.json)

**Example 401.** All six students ranked column 4 first and column 5 second. Only column 5 wins with perfect continuation. Both teachers chose it. On example 578 all six recovered a win. [Inspect the two positions](Runner.html). These are selected cases, with zero-based record indices and one-based displayed columns.

**Next experiment.** Keep capacity fixed. On independently generated games, make out-of-sample student proposals, spend deeper searches on disagreements and teach the margin between the actual leader and runner-up. Compare against equal-cost uniform teaching. Count both newly corrected and newly spoiled actions, and test full-game performance on a fresh, preregistered population. The solver and ARENA must remain outside acquisition.
