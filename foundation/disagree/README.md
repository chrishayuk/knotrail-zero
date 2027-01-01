# Learning from disagreement

**The challenger stopped at the internal test.** The more informative result came from an auxiliary experiment. Six graphs turned the same losing move into a forced win. Only two finished within the five moves promised by the tactical calculation. The others sometimes chose another tactic even with a win immediately available. They all eventually won.

[Play either example offline](Challenge.html) · [Executable notebook](Disagreement.ipynb) · [Reproduce](RUN.md) · [Protocol](PLAN.md) · [Raw records](results/)

## A computation worth inspecting

On transfer board 10,909, frozen Foundation 2 Direct picks column 3. The external solver grades that move a loss. Build 1 with the tactical extension picks 5. Playing against every defence in a separate verifier produced six wins in three moves and seven in five, including the initial placement. Try blocking in column 6. The player responds in column 3 and can now win in two different columns.

Two teaching histories within this fit contained the following argument. The proposed placement creates one immediate threat. The opponent must block one file away. Our counter on the opposite side creates a double threat. The actual training lines were `0666243135024556` and `646514432321`, using zero-based digits. The placements, blocks and counters were 5–6–4 and 4–5–3 in displayed columns.

Deleting application edge **10025620** from a disposable copy left the scorer, routing plan and other bindings intact. The choice reverted to losing column 3. Reopening the earlier graph reinstated column 5 and the complete winning strategy. That edge controlled whether the tactic could influence the move. After the block, the scorer actually chose a different winning counter from the one in the original certificate. Historical replay uses the fixed base policy and recovered application list. It grants no live authority.

### How much did learning contribute?

We supplied a tactical grammar and the spatial interpreter. They use line intersections, gaps and landing masks without recursive evaluation or simulated games at inference. On training actions with high search scores, Zero reconstructed short arguments and retained block and counter offsets recurring across at least two opening groups, identifying translated and reflected instances. This yielded 568 training examples across six histories and 11–20 retained bindings per history. The Core graph contains a shared predicate body and addressable binding edges. Zero implements this restricted extraction, inspired by Learn's lemma experiments. The system did not invent the grammar or directly import an arithmetic proof engine.

On 5,862 exposed but filtered decisions, learned banks fired 16 times per build on average against 7.90 for equal-size random banks. Even the full grammar had **zero** new winning moves on that sample. We froze a [second tactical check](TRANSFER.md) before drawing 16,384 new positions with 8–19 stones. These were synthetic positions from training-side ancestors, with exact training and prior diagnostic boards excluded. The solver ran only after all choices were recorded. A grid referee independently checked 1,508 position, move and offset matches. Twelve counters won immediately, 1,496 produced the double finish.

| Static extension | Positions firing | Moves changed | New winning choices | Winning choices lost |
|---|---:|---:|---:|---:|
| Abstain | 0 | 0 | 0 | 0 |
| Random offsets | 302.48 | 208.94 | 0.95 | 0 |
| Shuffle counter offsets | 757.17 | 496.33 | 2.17 | 0 |
| Acquired offsets | 884.17 | 564.33 | 2.83 | 0 |
| All 64 supplied offsets | 955 | 604 | 3 | 0 |

Means over six histories on the same positions. Random draws use 100 equal-count sets per history. Shuffling can collapse duplicates or yield infeasible offsets. Rates differ. The designated bank zero converted two of three. The unrestricted grammar found all three, so the experiment supports selective reuse but gives no evidence of extra playing strength over the supplied rule. Lower binding count alone cannot establish CPU savings.

The three distinct improvements comprised two draws converted to wins and one loss converted to a win. Of 955 unrestricted hits, 952 already had a winning incumbent move. Move grades assume optimal continuation. We separately followed the actual unmodified tactical policies on all 17 improved history–position combinations through **20,469 terminal reply lines**, with no losses or draws. Only 2/17 completed within five plies. Some took 19. A post hoc immediate-win priority brought five-ply completions to 11/17 and 3,985/5,305 across all active history–position cases. The latter denominator includes positions where the learner kept the incumbent. Longer play on the other roots remains unchecked. No blanket strategy preservation or match claim follows.

[Fragment design](FRAGMENT.md) · [Control results](results/tactical.json) · [Continuation counts](results/continuation.json)

## Competitive test

Each student inherited the first 188 trees of its corresponding depth-12 parent, then fitted 32 trees at fixed maximum depth six. We recorded 18,432 autonomous decisions across three 1,024-row waves per history. Each final student used two waves. Histories used distinct random streams and shared the previous player lineage. The committee arm also shares the six prefixes. The teacher scored every tactically admitted move after the existing immediate win and safety masks. No neural player, solver labels, opening book or simulations entered Direct execution. Training used only Zero search and student experience. No student saw the competitive outcomes during fitting.

| Procedure | Development vs Foundation 1 | Teacher repairs captured / 218 | Also wrong on teacher damage / 101 |
|---|---:|---:|---:|
| Inherited prefix | 60.26% | 46.00 | 15.67 |
| Uniform full actions | 60.76% | 49.33 | 15.83 |
| Disagreement weighting | 60.35% | 51.67 | 15.67 |
| Pairwise preference | 61.18% | 52.50 | 16.67 |
| Relative margins | 60.98% | 52.33 | 16.00 |
| Shared errors | 60.92% | 51.67 | 16.33 |
| Expanded relationships | 60.74% | 53.00 | 16.33 |
| Updated student experience | 61.15% | 51.00 | 17.67 |

The first column uses 192 opening pairs, the other two use repeated evaluations on 5,946 archived turns. Figures are six-build means. The paired development difference between preferences and uniform was +0.41 points [−0.85, +1.68] before accounting for selection. We nominated the point leader as specified.

| Fresh internal test | Mean score | 95% across 192 pairs | 95% across six builds | Designated build |
|---|---:|---:|---:|---:|
| Pairwise vs Foundation 1 | 58.25% | 55.63–60.86 | 56.69–59.80 | 57.03% |
| Pairwise vs frozen Foundation 2 Direct | 49.02% | 46.98–51.07 | 48.31–49.74 | 49.48% |

The frozen player scored 57.68% against Foundation 1. On those same openings the new player's increase was +0.56 points [−2.27, +3.40]. All six fell below parity against frozen Direct. Opening intervals average histories before calculating a paired t interval. Build intervals condition on these openings. Neither captures all sources of uncertainty. **No ARENA screen or confirmation was run.** These eight-stone openings are outside the earlier six-stone estimand.

The preference and margin arms used two leaders on 7,510 of 12,288 training rows. Every fourth example and every missed top-two target kept all admitted alternatives. Preference uses signed targets and margin uses the original compressed scores, centred within the pair. Equal raw scores break by ascending column during fitting. Deployment uses centre-first order, static guards and a 0.05 Foundation 1 fallback. The disagreement arm triples weight when the raw leader misses the best teaching score. Shared mistakes use at least four of six guarded prefix leaders. Expanded adds 38 supplied observations. Iterative changes both the fit schedule and the second wave of student experience, so it cannot isolate the effect of either. Across the shared tapes we logged 120,477 action scores and 2,385,816,539 search calls. Observed generation and teacher CPU was 89.89 seconds and fitting 28.11 seconds, excluding inherited acquisition, graph installation, verification and evaluation. Evidence budgets match more closely than compute.

### Where 401 fails

Every one of the 42 final fits still chose column 4. Only 5 wins under perfect play. The old depth-12 students already see **17 different values among 188 observations** for those moves. A single threshold could distinguish the two actions here. That says nothing about which rule generalises. Across the six old students, the largest contribution favouring 4 came from trees first diverging on feature 10, two opposing stones on an open line through the landing. Feature 113, outgoing opponent gap links, also favoured 4. Feature 9, analogous lines with one opponent stone, favoured 5. Summed margins in integer units were +40,426, +25,729 and −15,945. These are first-split attributions, not independent causal effects.

At depth 9 the teacher scored 4 and 5 at −125 and −59. At depth 10 it detected forced defeat after 4. Depth 12 scored them −1,001 and −91. The latter is heuristic. Independent perfect play supplies the winning grade for 5. Following the teacher after 4 and enumerating every defence gave 523 attacker decisions and 434 terminal lines, all losses within 11 further moves. [Inspect the certificate](results/401.gz)

On the full archive the nominated procedure corrected 69.17 and spoiled 83.17 decisions per fit relative to frozen Direct. It copied the exact damaging teacher move on 10.83 of the 101 regressions. Removing 15 incidental training transpositions leaves 5,931 turns, 68.33 corrections and 83 losses. This is a diagnostic of fixed states and cannot measure post-divergence results.

### Exposure and limits

The 607 untouched historical groups remain unused. We sampled disjoint development and internal panels from previously exposed six-stone parents, excluding the previous 256 diagnostic parents. Two more sets of 800 parents each are reserved by deterministic ordering without drawing their continuations. These are new continuations of previously exposed starts. Downstream convergence and shared historical ancestry remain possible.

The initial exclusion helper represented an odd-turn board from the wrong side. We corrected it and independently rebuilt all six histories. All 54 training graph receipts and the teaching tapes matched. A separate grid identity check found zero exposures among the new teaching roots and their recorded prefixes for the 23 quarantined boards, including reflections. A historical ten-ply student's pool contained a transposition at row 4,595 of history 2. That row lies beyond the 2,688 rows used in its depth-12 counterpart. This experiment inherits the depth-12 prefix. Historical exposure is not globally ruled out.

**Next test.** On independent self-play, compare reasoning fragments chosen for recurrence with those chosen for a verified improvement over the current move. Use the full grammar and a rate-matched random restriction as controls. Compare reapplying the rule with carrying a short, verified plan to completion. Keep the competitive gate closed until a candidate beats frozen Direct.
