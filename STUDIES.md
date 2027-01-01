# The studies

The experiments of Knotrail Zero up to Championship II, with what failed as well as what worked. Later ones are in [RESEARCH.md](RESEARCH.md) and [foundation](foundation/README.md). [REPORT.md](REPORT.md) is the full report, and [REPRODUCE.md](REPRODUCE.md) has commands that check the main claims, and says what cannot be rebuilt yet.

**What did Zero learn to do without search?** Across every four-move opening played in both colours, the three mixed-start policies averaged 64.60% against 30 simulations per move and 40.46% against 100. One earlier checkpoint scored 52.14% against 100 across five fresh match seeds. The [search-free study](results/composition/README.md) also tests recursive composition, tactical retention and what happens when the teacher gets more search.

[Completed research and storage inventory](results/maintenance/README.md) lists the studies retired from routine runs, the evidence retained and the recovery paths.

**[Zero Arena tournament](results/tournament/README.md)** tested 66 frozen players. Across all four-move sequences in both colours on three streams, the reflected replay repair scored 61.65% against MCTS 100 without search. Pairing it with a reflected consolidated value function gave 86.80% with 100 simulations. Reflected consolidation won the head-to-head league. The best score with 1 ms of processor time per side per move was 60.81%. Open **Tournament** in [Zero Arena](arena/README.md) to compare the players.

**[Championship qualification](results/championship/README.md)** repeats the 10× comparison over 14,406 games, tests Guided up to 10,000 simulations and examines all five consequential endgame errors. Zero Direct, Guided and Champion are playable in Arena.

**[Neural challenge](results/challenge/README.md)** trains Knotrail Zero and three independent AlphaZero-style opponents from scratch. Compare their [interactive learning curves](results/challenge/curves.html) offline or play the [neural opponents](neural/README.md) in Arena.

**[Zero III · Which learned relationships transfer?](results/represent/README.md)** compares conditional tables, recursive reuse and three neural controls on the same perfect evidence. In 12,288 games, the recursive player scored 11.13% against ARENA Direct and the whole-board control scored 18.60%. [Explore each learned connection](results/represent/inspect.html).

**[Zero III · The privileged teacher diagnostic](results/privileged/README.md)** isolates perfect instruction from competitive training. On 1,024 fresh openings the primary solver-trained diagnostic scored 23.61% against ARENA Direct. Visit imitation scored 25.27%. [See how training and transfer change with more examples](results/privileged/transfer.svg).

**[Zero III · Investigating partial preferences](results/investigate/README.md)** tests whether Zero can learn that one move beats another while leaving a third unresolved. The partial rule produced more correct comparisons and fewer reversals. Across 56,320 search-free games the study found no clear playing advantage. The partial learner lost more guaranteed strategies in all three 576-term histories. [See the three moves](results/investigate/partial.svg).

**[Zero III · Evidence, objectives and optimisation](results/objectives/README.md)** holds both vocabularies fixed. On 274 consequential cases, ranking actions reached 257 correct with exact evidence and 149 with Zero's own 64-simulation estimates. The independent search-free championship covers 44,032 games. [Compare the objectives](results/objectives/evidence.svg).

**[Zero III · Structural learning](results/structure/README.md)** tests whether conflicting teacher decisions can guide the discovery of new terms. Two vocabularies could express optimal decisions on all 618 sampled positions under a single set of weights. The fitted players remained far below that ceiling. [See the two boards that require opposite rankings](results/structure/witness.svg).

**[Zero III · Acquired Intelligence](results/zero-iii/README.md)** asks how much search a direct policy can internalise. [Two recorded boards](results/zero-iii/conflict.svg) show why a single reweighting cannot reproduce some decisions together. The first students gained strategies and lost others. ARENA Direct still won the independent matches.

**[Championship II · review](results/championship2/README.md)** brings the autonomous DISCOVER player into Zero Arena. Zero III Guided scored 58.45% against ARENA at one process CPU second per move on 512 fresh openings in both colours. Without search, Zero III Direct scored 35.55% against ARENA Direct. The [integration guide](championship2/README.md) covers the frozen players, paired controls and WebAssembly handoff.

**[Clock championship](results/clock-cup/README.md)** covers 5,632 games against the frozen ARENA Education checkpoint. Zero Guided scored 57.91% at one CPU second per move. Zero Direct scored 23.83% with both players search-free. [Terminal replays](results/clock-cup/replay/README.md) explain the simulation counts.

**[Independent ARENA comparison](results/crossover/README.md)** measures the frozen players on 6,705 solver positions, matches them against ARENA Education’s published neural checkpoint and records actual search throughput on six CPU clocks. [Review a game](results/crossover/review.html) to see exactly which moves surrender a win.

## The question behind the retention studies

**Can Zero keep earlier abilities as it learns new ones?** Cumulative learning is the priority. One search-free Connect Four policy cleared all three original retention targets and scored 54.79% against 100 simulations per move on fresh four-move match streams. On unseen positions it lost nine solved answers relative to the later player. The [retention study](results/retention/README.md) traces 202 lost answers, tests five interventions and follows six training runs for 100 generations each. The [offline explorer](results/retention/explorer.html) shows how individual weight changes affected play.

The [30-generation comparison](results/context/README.md) separates weight drift from the effect of added patterns. Averaging the policy and evaluation beat both endpoints in follow-up matches with search, while losing 88 of 207 newly correct answers. The first learned context conditions offered no clear advantage over ordinary growth.

In a separate [bounded replay study](results/rehearsal/README.md), Zero tested private revisions for 120 steps per method and training seed. Looking up affected terms found 31.86% of historical examples harmed by a proposal, versus 13.00% for uniform sampling. The system could repair agreement with earlier search while still losing forced wins.

The [future value study](results/future/README.md) tested 576 pairs of memory choices in 2,304 private branches. Their effect on subsequent games was hard to predict. In 112 of 152 forced wins lost by uniform replay, Zero chose a winning first move and failed later. Averaging the starting and final policies scored 44.50% against MCTS 100 on three fresh opponent streams, up from 40.47% at the start. Forced wins still declined.

The [conditional strategy study](results/strategy/README.md) checks every legal defence against frozen direct policies. Sixteen of 27 lost guarantees still passed the original sampled-line test. Restoring the historical continuation recovered 20 of the 25 losses where the opening move remained winning. The [offline case explorer](results/strategy/case.html) shows how two learned computations changed a move and why the resulting policy could still lose. A separate 1% moving average scored 45.29% against MCTS 100 on fresh streams.

In the [wake and sleep study](results/consolidate/README.md), five-generation sleep sometimes improved the direct player during a session. Every schedule extended to 500 steps still lost earlier guarantees. A private repair that searched the first differing decision on defensive counterexamples improved fresh guarantees from 25 to 41 across three seeds. [Try a defence against the before, after and repaired players](results/consolidate/case.html).

The [counterexample repair study](results/repair/README.md) found that the first divergence still preserved a forced win in 85 of 172 failures. Repeated repair held more guarantees after 500 steps but weakened ordinary play. [Try two interventions separately and together](results/repair/case.html) on the same board.

In the [complete strategy study](results/capability/README.md), a learned handoff between two direct policies retained 71/71 original guarantees and won three positions that defeated both policies separately. The second cohort retained 68/80. [Play the three positions and remove a shared computation](results/capability/case.html).

The [routing study](results/route/README.md) recovered all 21 training strategies affected by term 176 using five learned tests. On the sealed population it lost four earlier wins and gained none. [Try the contextual switch and compare handoff times](results/route/case.html). A shared template dictionary preserved the full handoff with 46.6% less compiled storage.

The [specialist study](results/specialise/README.md) measured how much the historical players could achieve with perfect selection. On fresh positions the available ceiling grew from 221 to 362 guarantees while the learned selector went from 146 to 117. [Explore all 600 historical policies and six prospective histories](results/specialise/explorer.html).

The [frozen specialist study](results/select/README.md) trained only the selector for 500 steps. On a fresh panel it raised guaranteed wins from 182 to 214 across six histories, reaching 54.6% of the switching ceiling. [Try four positions](results/select/case.html) where every specialist can be beaten separately.

The [1,000-step selector study](results/generalise/README.md) found improvements over step 500 on four new tactical samples. On the final holdout the selector won 185 of 395 available strategies and retained 151 of 177 original wins. Three quarters of missed opportunities across the new samples still had a winning continuation after the first decision.

The [continuation study](results/continue/README.md) compared three training schedules with five frozen specialists. Intermediate and random starts tied at 328 complete strategies on two fresh populations. In a separate [guided pilot](results/continue/curve.txt), one simulated continuation at disagreements raised match points from 42.58% to 46.41%.

The [adversarial study](results/adversary/README.md) found 144 cases where the selector left the five specialists’ winning region before losing the theoretical win. Only 89 of 257 local corrections restored the complete strategy from the original position. Adversarial replay scored 349 guarantees against 354 for uniform sampling on two new panels.

The [capability study](results/achievable/README.md) asks which theoretical wins Zero can actually finish. The execution forecast ordered 54.84% of same-board comparisons correctly. Using it to [allocate a fixed number of rollouts](results/rollout-budget/README.md) helped more than using it to change moves directly. [Explore the counts by panel and training history](results/achievable/explorer.html), including the effect of fixing one failed decision.

In a [separate test of a sixth specialist](results/handoff-replica/README.md), two new fits kept all 1,473 guarantees of the entering player and gained 15 and 10. Both retained about 84% of the much earlier generation-100 wins. The one-pass selector remains the default.

One [combined player](results/accumulate/README.md) kept the 1,473 entry wins and added all 23 distinct refit gains. On four new panels it kept 728 and added 13. The learned alternative preserved every protected training win over 500 proposals but lost five entry guarantees on the new panels. Repeated lossless acquisition remains open.

The [immutable behaviour study](results/behaviour/README.md) repeated the A+B comparison on four more fresh panels. A+B kept all 737 entry wins and added six. Compiling demonstrations from 896 earlier configurations per history added another four and lost one. Every gain was a recovery. The direct player uses [up to five changes to A+B](results/behaviour/deltas.txt) per history.

Future acquisition studies should compare against A+B and report retention, historical recovery, discovery relative to a named inventory, and composition beyond individual components. Composition can overlap with either recovery or discovery. Track these by strategy identity and include inference cost.

The [interference study](results/interfere/README.md) found that 1,526 of 1,529 damaging revisions applied the same cell to conflicting decisions. [Inspect the paired training boards](results/interfere/explorer.html). Adding learned context restored 730 of 731 repairable failures and preserved all training wins for ten revisions in every history. On fresh boards the protected player gained 39 guarantees and lost 76 against A+B.

The [generalisation study](results/trust/README.md) found that 11 learned exceptions had support from ten positions, but none had support from ten separate games. Only one of six drafts passed both qualification waves. Across four sealed panels the resulting player preserved all 769 A+B guarantees and gained none. [Explore the thresholds and individual histories](results/trust/explorer.html).

The [symmetry study](results/symmetry/README.md) found that combining each frozen specialist’s scores across reflected boards increased search-free score against MCTS-100 from 40.34% to 47.11%. It gained 568 complete wins on fresh positions and lost 179 relative to A+B. [Inspect the proposals on 233 reflected failures](results/symmetry/explorer.html). The shared scorer remains experimental.

The [symmetry follow-up](results/equivalence/README.md) reproduced the advantage of shared scores across five opponent budgets. Fixing the orientation for a strategy transferred all 1,022 fresh guarantees to reflected boards but lost 176 A+B guarantees. One regression test shows how returning the same move with a different controller changes a complete strategy.

The [historical access and controller study](results/context-access/README.md) tested nine memory conditions. With independent self-play, summaries using 9.04% of the old lesson payload retained 114 of 183 original guarantees, against 83 for full replay. They acquired 19 fewer guarantees. The learned controller did not beat the simpler controls.
