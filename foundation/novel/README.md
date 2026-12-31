# Zero Foundation 2 · Beyond inherited intelligence

**The search-free Othello challenger beat Foundation 1 Direct on fresh openings across two separately fitted cohorts.** In the replication, all six fits won 33–40 endgames each that no selector could win using only the moves of three frozen Direct policies. The strongest evidence supports learning to score *all legal moves* late in the game. The experiment found no reliable additional benefit from inherited teaching or from learning which feature products to use.

Keep Foundation 1. The challenger lost existing guarantees, uses more CPU per late decision and has no browser qualification. No website or championship work is part of this branch.

[Offline experiment](Beyond.html) · [Notebook](Beyond.ipynb) · [Initial protocol](PLAN.md) · [Replication](REPLICATION.md) · [Teaching intervention](ABLATION.md) · [Earlier levels](PARENTS.md) · [Raw and derived receipts](results/)

## The three boards to try

The demonstration shows a strongest legal reply line against each fixed strategy. The highlighted move is the player's proposed move. Select an alternative teaching history or withdraw a layer. Arrow keys step through the trajectory. R resets the selected board. These are post hoc examples from independent examination positions, numbered from zero across the two replication panels.

**70 · The missing move.** All three earlier VALUE fits suggest A1. Against perfect replies it loses by eight even with optimal subsequent play. Only H5 wins, by ten under optimal play. All six new fits chose H5 and guaranteed victory. In fit 9 the full strategy guarantees at least eight discs of margin. Leaving the six-empty layer in charge of the first decision and reverting to A afterwards permits a draw. On this board all six fits fail with either the earlier layers alone or the final layer alone. The additive control also wins.

**488 · How earlier knowledge changes later acquisition.** Fit 8 saw the same 768 final-stage fitting roots, actions, opponent protocols and random streams in four branches. We changed which earlier scorer supplied the learner's subsequent actions while producing teaching outcomes. At execution all four branches had the identical original earlier scorers. All four final scorers passed private qualification.

| Earlier scorers used to teach | Move | Worst final margin |
|---|---|---:|
| Neither, Direct A instead | H1 | −2 |
| Two-empty only | H1 | −2 |
| Four-empty only | H1 | −2 |
| Both | F1 | +8 |

All three Direct predecessors choose H1. With optimal play thereafter H1 can at best draw. The new move F1 can win by eight. Withdraw the four-empty scorer at execution and F1 now loses by six. This isolates two roles of an earlier computation. Only one of the six primary refits won this particular board. The four-empty teacher itself was held fixed and already had two-empty ancestry. Removing an invocation does not erase its history. The causal comparison concerns this training procedure and these fixed alternatives.

**14 · The reverse.** For fit 10 the routes with either teacher or neither choose A2 and guarantee four. Both together choose E8 and lose by two. Across all 3,072 fit–position pairs the joint condition alone succeeded 13 times, and alone failed 19 times. Nine of the 13 successes exceeded even the three-player routing ceiling. The six fits share 512 roots. These counts describe individual effects. They cannot establish a general improvement from inherited teaching.

## 001–002 · Establish what could be won

The archived Repair panels were exposed diagnostics. Their roots were held out of acquisition. Replayed action streams matched exactly for Direct A, Direct B, Hold, Reset and Retain across 1,536 roots. Counts were 510, 535, 587, 618 and 620. Retain had 24 wins outside A and B. Reset already won 23 of these. Of the 24, the first six new search-free fits won 14–18 each, nine in all fits and 22 in at least one. Only 1–4 per fit matched Retain's full recorded tree of decisions. These are independent solutions using new teaching games. They do not establish imitation of the old strategy or exact compilation of its reasoning.

A is Foundation 1 Direct VALUE fit 1. B and C are VALUE fits 0 and 2. The wider set adds Hold, Reset and Retain using the original paired investigation rule. The routing ceiling permits the best possible choice among A, B and C at **every** own turn, even with hindsight. The opponent may choose every legal response. The result bounds every strategy restricted to those offers, including perfect switching. The unrestricted test also allows every legal own move. Passes are compulsory. Draws count as failed guarantees. All solver labels were generated or inspected for assessment only.

| Six empty squares | Exposed archive | Initial fresh | Independent replication |
|---|---:|---:|---:|
| Roots | 1,536 | 512 | 512 |
| Direct A | 510 | 153 | 170 |
| Union of A and B | 603 | 181 | 204 |
| Retain | 620 | 185 | 208 |
| Union of six named predecessors | 653 | 191 | 219 |
| Optimal switching among three Direct fits | 678 | 195 | 223 |
| Perfect unrestricted play | 873 | 265 | 290 |
| Repairable failures of the six | 220 | 74 | 71 |
| Unwinnable even with perfect play | 663 | 247 | 222 |
| New primary strategy, mean wins | 723.33 | 213.17 | 237.67 |

The historical records also have extra earlier model outcomes on panels 0 and 1. Intersections with those are in metrics.json under historical.older. Claims of strategic novelty are scoped to named controls. No claim covers every Zero player or every conventional engine.

## 003–005 · What the learner did

Each fit starts with the same frozen competitors. Above six empties it plays A. For each of three successive two-ply bands, Zero creates 768 independent training roots, 192 private roots and 96 reserved roots with at least two legal actions. It investigates every move by playing to termination against A, B and two sampled opponents. Each line contributes the signed outcome plus the final disc margin divided by 24. No exhaustive opponent tree or oracle labels enter training. The root moves are compared by centring within each position. The player uses the next higher even stage when the number of empty squares is odd.

**Supplied machinery.** The Rust adapter computes 28 observations on a legal immediate successor. They count changed discs, ownership, vacancies, legal placements, overlap, predicted persistence, adjacency and two predecessor votes. The learner has a linear comparator and a catalogue of 406 pair products including squares. It fits regularised least squares, greedily adds six products by residual correlation and refits. Zero supplies the grammar, observation definitions, stage order, selection rule and loss. It learns coefficients and product identities from playing consequences. Inference evaluates immediate move attributes, with no simulated continuations, minimax or MCTS. Direct candidates can still be expensive. Both A and B are computed for the input votes.

**Shared architecture.** The isolated Learn 0.2 alpha consumer persists the primary numeric programmes, evidence identities and permissions in Core. Each level must improve paired terminal score over A on the private panel. A failed level can be reconsidered once on the reserved panel with positive cumulative evidence. Earlier teachers are cold-reopened and accessed through their actual promotion grants. Their implementations are reused in the continuation producing labels. Ancestry before the supplied frozen models is incomplete and declared unknown. The game optimiser and execution adapter remain in Zero. The existing acquisition and qualification API is not a general discovery algorithm.

**INVENT.** The original three-port edit worker received disagreement, agreement with B and a proposal outside A/B as its Boolean inputs. A positive decision deploys the generated move. The first private panel nominates a wiring and the reserved panel checks it. This diagnostic shares upstream evidence and is evaluated on the fresh exam. One of 18 edits passed. The gated edit scored 40.63% guaranteed wins compared with 40.46% unedited and 41.63% unrestricted. A forced random wiring reached 33.40%. We have no evidence that the original INVENT permutation mechanism drove the gain. Scoring all legal actions changes the supplied action space. We have a finite impossibility witness for the old routing language. We did not prove that a new score is inexpressible by every reweighting of the earlier features.

## 006–008 · Independent qualification

Each cohort has six separately seeded training histories. Both seats of each opening are averaged. All arms use identical starts and shared seeds where applicable. Openings alternate 8 and 16 random legal placements. The first exam used 256 opening pairs against A. Replication used 1,024 fresh pairs against A and 256 separate pairs against UCT 300. There was no selection on disagreement, endgame quality or player strength. All candidates use A through the earlier game. The replicated table shows percentages. The endgame column measures guaranteed wins against every legal reply. Game columns count wins plus half draws.

| Player | Endgames | vs A | vs UCT 300 |
|---|---:|---:|---:|
| Foundation 1 A | 33.20 | 50.00 | 59.08 |
| Retain with sampled investigations | 40.63 | 53.17 | 61.62 |
| Primary limited to A/B moves | 37.89 | 52.14 | 61.13 |
| Earlier scorers alone | 39.97 | 52.89 | 61.72 |
| Final scorer alone | 37.92 | 51.33 | 61.18 |
| Immediate disc count heuristic | 28.32 | 48.36 | 54.59 |
| Limit opposing mobility heuristic | 41.80 | 51.27 | 61.13 |
| Shuffled fitting credit | 32.13 | 49.84 | 58.76 |
| Random products | 46.42 | 53.38 | 63.43 |
| First six fixed products | 46.65 | 53.35 | 63.67 |
| Ordinary additive growth | 46.58 | 53.51 | 63.66 |
| A supplies teaching continuations | 46.00 | 53.54 | 63.69 |
| **Primary, acquired teachers and products** | **46.42** | **53.38** | **63.17** |

* Initial score against A was 52.90% [51.26, 54.53]. Replication reached 53.38% [52.55, 54.21]. All six refits exceeded 50%, ranging from 52.27% to 53.88%. The mean margin was +3.38 pp [2.74, 4.01] across fits. The original frozen fit 0 independently reached 53.15% on the replication openings.
* Against UCT 300 the absolute score interval was [59.19, 67.14]. Relative to A on identical UCT openings the gain was +4.09 pp [2.07, 6.10] across openings and [3.51, 4.66] across fits. UCT has a simulation budget. This is not an equal-time championship.
* The endgame improvement over A was +13.22 pp [10.11, 16.32] across roots and [12.44, 13.99] across histories. Relative to restricting the **same** scores to A/B, all-action play gained 8.53 pp [6.00, 11.06] over roots. Each fit gained 36–42 wins outside the six predecessors and 33–40 beyond perfect three-player routing. Twenty-two of the latter were common to all six, 54 appeared in at least one. No assessment-derived label was used to decide how to play.
* Across the same 512 roots the new fits retained 160 of A's 170 wins on average, lost 10 and gained 77.67. Every fit lost 8–13. The progression in mean guarantees was 170 → 186.83 → 204.67 → 237.67. The three steps gained/lost 17.33/0.50, 28.50/10.67 and 39.50/6.50. There were 92 fit–position wins requiring both the earlier and final programmes, including 65 beyond the three-player ceiling. Net growth coexisted with forgetting.
* Holding earlier deployment fixed and substituting the final scorer taught by A changed the estimate of parent benefit from −0.23 pp initially to +0.23 pp [−0.45, 0.90] on replication endgames. The complete-game effect of inherited final-stage teaching was −0.26 pp [−0.56, 0.04] against A. Parent value did not pass the registered test. The additive alternative performed similarly. No advantage of the selected products over simple growth was established.
* Every primary scorer passed the first private screen. The deliberate four-empty withdrawal therefore tests a forced outage. All six original scorers recovered on one bounded check and reproduced the original policy. Unconditional restoration gives the same outcome. No evidence establishes optimal recheck timing.

Intervals are paired t approximations over paired starts or roots after averaging over fits, and separately over six fit means. They do not combine both sources of uncertainty. The hypotheses concern the registered primary arm. Additional controls, individual cases and parent interventions are exploratory and share positions.

## What counts as new?

These are independent annotations. A single root can qualify under several headings. Preserve the set of predecessors, state including side to move, policy revision, continuation and evidence scope with each label.

| Outcome | Operational test | Finding |
|---|---|---|
| Recovery | A previously successful programme is available again | Forced withdrawal and restoration reproduced all six primary policies |
| Consolidation | A strategy or capability survives a reduction in execution work | 22 of 24 historical capabilities appeared somewhere without rollout probes. Only a few exact strategy streams matched. No full cost-equivalence claim |
| Composition | A whole policy wins where each part in isolation fails | 92 confirmation fit–position cases for the early and final layers |
| Invention | A verified result exceeds a defined representational bound | 22 common confirmation wins exceeded arbitrary routing among A/B/C. Humans supplied the larger action language. Autonomous invention of that language remains open |

The post hoc [parents test](PARENTS.md) independently measured the earlier teachers. On 256 two-empty roots each two-empty scorer guaranteed 117 wins, five beyond the optimal three-player ceiling, while losing one of A's 103. On 256 four-empty roots the complete earlier programmes guaranteed 118–124 against A's 90, including 14–20 beyond the ceiling and 0–3 losses. Fit 8 had 16 beyond the ceiling. This confirms that the teachers themselves execute previously unavailable strategies within this comparison. It does not identify a specific earlier guaranteed victory as the cause of a later one.

**Learn recommendation.** Log a separate edge for a programme that produced teaching outcomes, with its grant and invocation policy. Keep offer-set ceilings distinct from direct-model performance. Qualification should compare the same downstream learner under altered producers, and again under altered live dependencies. For QLM an analogous control would vary the producer of continuation evidence while holding the final inference vocabulary and earlier deployment fixed. The game result does not establish language transfer.

**Next experiment.** Challenge the smaller additive learner on independent non-random openings, different opponent families and longer endgames. Require the product or inherited learner to improve on it at equal measured cost. Preserve individual win identities throughout. No general claim about search, neural networks or champions follows from this bounded test.

## Reproduce and inspect

All commands start in the Foundation worktree root. Keep Python assertions enabled. The short verification only requires Python 3.12 and rustc. It recompiles the independent ray scanner, checks paired games and proof streams, recalculates metrics and checks every result digest. No engine, registry access, solver download or training is needed. Open Beyond.ipynb in its own directory or run Beyond.html directly.

```sh
bash foundation/novel/check.sh
python3 foundation/repair/verify.py
```

For acquisition, use the [alpha setup](../alpha/README.md), [INVENT sources](../invent/README.md), NumPy 2.4.2 and the [frozen native Othello engine](../cup/REPRODUCE.md). The run used the existing macOS arm64 binary in native.sha256. The first three-port adapter imports the original Foundation Python helpers including CPU PyTorch. No neural model is executed. The alpha crate and INVENT research snapshots are external dependencies. The full check reconstructs programmes, plays the examinations again, repeats the interventions and compares results without changing stored receipts. Run in a separate local checkout. A portable archive review does not require those dependencies.

```sh
bash foundation/novel/check.sh --full
python3 foundation/novel/player.py --review
python3 foundation/novel/player.py --fit 8 --board 488
python3 foundation/novel/player.py --fit 9 --moves 13
```

The last command reads a legal opening. Supply move history as hexadecimal bytes from the initial position, A1 = 00 and pass = 40. The demonstration and player are separate. The player reconstructs the frozen score from the Learn history. The demonstration replays stored counterfactual lines and the resulting positions. Its perfect first-move values are checked by another grid implementation.

**Evidence map.** roots and tapes files contain earlier learning trajectories. history files reconstruct the qualified graph from the ordered log and include all stage trials. Their grants refer to the predecessor records and label digests. Refit 6–11 used the same acquisition routine as 0–5. The aliases in index and confirm-index address the policy streams in the matching exam shards. Identical programmes are evaluated once. Choose row i by concatenating numerical shards of a panel, then concatenate panels. The ordered action sequence for a guarantee visits all opponent replies in ascending square order and stops at the first refutation. The offers dictionary is keyed by the side-to-move bitboard and its opponent. metrics.json retains win identities, gains and losses for each history. branches, counter and contrasts files hold the factorial teaching experiment. lineage.json summarises its reversals. Additional six-empty teaching branches are generated from original training starts only. Roots were checked for symmetry overlap across NOVEL and the listed earlier populations. Opening prefixes, later transpositions and unknown ancestral positions may overlap.

**Accounting.** The independent [ray scanner](independent.rs) checked 853,936 development lines, 285,696 complete game records, 132,096 policy trees and 3,072 unrestricted and restricted ceiling comparisons. The separate parent intervention checked another 217,864 continuations and 12,288 verdicts. These are replay counts including shared roots and repeated policies. The scanner verifies legality, outcome and reply coverage conditional on the recorded moves. Deterministic native regeneration separately verifies model attribution. Twelve reopened histories matched 6,144 decisions per arm. A local cold-cache root microbenchmark averaged 19.33 µs for A and 59.37 µs for the Python-adapted primary, excluding startup and restore. The numeric layers average 2,203 JSON bytes excluding the shared players, machinery and history. The full timed stage rerun recorded 137.85 CPU seconds in user and system time, excluding builds and final independent audits. New research receipts occupy about 10 MiB. Timing is descriptive and varies by machine.
