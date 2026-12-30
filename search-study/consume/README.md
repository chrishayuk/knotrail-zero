# Zero V · What happens after a graph learns a rule?

**The graph recovered the entire earlier Othello persistence result, learned to use those predictions and continued learning after a restart.** The best evidence for a competitive gain concerns access to persistence in general. The extra coverage of the richer programme gave little advantage over simple repetition. The established VALUE player remains the reference.

[Reproduce the study](reproduce.md) · [Inside the graph](architecture.md) · [Initial protocol](protocol.md) · [Raw evidence](results/)

Four offline exhibits illustrate different claims. Save each HTML file and open it locally.

* [Replace node 305](node305.html) to see all 16 changed predictions and reverse the edit.
* [Change the authority of a learned term](decision.html) to save one guaranteed win and lose another. Try every reply and compare folding the term into its parent.
* [Follow a 40-round inference](inference.html) from a fixed table learned on 8×8 boards. The slider advances the reasoning while the pieces stay still.
* [Choose three moves](interaction.html) and see why the new adjustment cannot be reproduced by the original feature weights.

## 1 · Did the original graph sacrifice coverage?

**Yes, on the same boards.** The reviewed eight-node programme marked a strict subset of the discs identified by the earlier PERSIST witness programme. Here permanent means the disc never changes colour along any legal continuation to the end of this position, even temporarily. We used the archived legal positions and exhaustive labels. These comparisons are retrospective.

| Examination | Boards | Permanent discs | Repeat second rule | Reviewed graph | Earlier PERSIST | New graph |
|---|---:|---:|---:|---:|---:|---:|
| Original PERSIST | 128 | 5,001 | 2,120 | 2,235 | 3,889 | 3,889 |
| PERSIST fresh | 512 | 20,004 | 8,555 | 9,098 | 15,642 | 15,642 |
| ACQUIRE second challenge | 1,024 | 41,283 | 17,875 | 19,038 | 32,299 | 32,299 |
| ACQUIRE stress | 17,408 | 687,057 | 295,963 | 314,801 | 533,835 | 533,835 |

The stress difference was **219,034 discs** (45.82% versus 77.70% coverage). None of these four methods made a refuted prediction on the stress set. First we ported the archived PERSIST programme into a graph operation. It restored the earlier coverage exactly. This located the deficit in the programme. Then we tested whether the graph could acquire the missing conditions from transition evidence.

[Coverage](results/coverage.csv) · [Native import](results/transport.csv) · [Newly fitted predictions](results/new-coverage.csv)

### The edit in the video

Use the **earlier, single-snapshot** repository [persist-0-chain](../acquire/results/persist-0-chain.sqlite.gz), history 0 after eight accepted rules, pin `335025839c47efe655d2326bd5c938d49a02c65264e1c915d80a72c6dd3841c5`. On a disposable copy replace the sixth computation at 305 with rejected alternative 1. The two later nodes remain structurally intact and execute with the changed input. On the **second ACQUIRE challenge**, 512 uniform and 512 edge-biased four-empty positions, **10 false claims disappeared** (2 uniform, 8 shifted) and **6 correct claims disappeared**. This measures disc predictions. It does not measure game wins. Undo gave a new pin with identical masks on all 1,024 boards.

The later [review-0-chain programme](../acquire/results/review-0-chain.txt) used more observations, rejected the earlier choice and selected alternative 1. Its 17,408-board stress result is the zero-refutation measurement. Do not describe that later player as making the ten mistakes. [Edit pins, positions and witnesses](results/edit.json) · [Replay script](node305.py)

## 2 · Earlier predictions can change what is learnable

[Protocol extension](induction.md). Three archived histories each supplied 2,048 games with snapshots at four scheduled times. One short game left four slots inactive. For each disc the learner observed where a move first changed its ownership. Rust supplied a language for displacements and neighbouring states, a test for possible explanations and the option to apply the rule repeatedly. The graph estimated which explanations were compatible with experience. It privately assessed tables from the first 128, 512 or 1,536 games on the final 512 games. Any observed new contradiction vetoed a trial. The learner received no exact permanence labels.

* With no starting marks, or only the first learned site, every proposed repeated extension failed qualification in all three histories.
* With the repeated second relationship or the reviewed graph, **all three histories selected the 512-game table**. All six selections agreed on eight learned rows. In history 0 the 128-game candidate added 2,673 claims with 126 observed contradictions. At 512 it added 2,335 with none. The largest candidate tied.
* On **32,768 additional six-empty boards**, the new table identified **730,458 of 939,669** permanent discs, with zero false marks. Its masks agreed exactly with the older PERSIST programme. Adding this representation to the graph recovered prior knowledge.
* Repeating a table learned without starting marks was dangerous. On the same boards, one pass of the unseeded proposal identified 393,090 discs without a false claim. Blind repetition marked everything, including **960,875 false claims**. That revision stayed private.

The decisive intervention is to distinguish what was available **during acquisition** from what was needed **during execution**. The selected table learned with previous marks returned the same masks when run from an empty set. We also tested this reduction symbolically on arbitrary 8×8 occupancy and colours. No earlier rule 300–307 could mark a disc outside a set closed under the new table. An independent first-flip argument checked 35,644 local category memberships. [Assumptions and limits of this certificate](architecture.md#external-certificate-for-the-recovered-table) · [Checks](results/certificate.json) · [Crossed experiments](results/crossed.csv)

### How far can the frozen computation travel?

A separate variable-size interpreter first reproduced the older programme's 19,072 eight-wide masks. It then used the **same learned rows** on 256 random and 256 edge-biased legal games per size, stopping at four empty cells. The evaluator independently traversed all endings from those boards. No mark was refuted. Depth counts synchronous rounds adding at least one disc, excluding the final unchanged pass.

| Size | Predicted permanent | Truly permanent | Boards needing over 8 rounds | Deepest round |
|---|---:|---:|---:|---:|
| 8×8 | 16,300 | 20,782 | 10 | 10 |
| 10×10 | 26,788 | 36,142 | 123 | 13 |
| 12×12 | 40,933 | 56,642 | 240 | 16 |
| 16×16 | 81,117 | 110,610 | 303 | 16 |
| 20×20 | 137,341 | 182,309 | 337 | 24 |
| 32×32 | 401,620 | 494,961 | 336 | 40 |

This tests scale transfer of a rule on late positions under the same game mechanics. The ordinary graph runner and playing experiments remain 8×8. The 40-round example was selected for depth. [All cohorts](results/size.csv) · [Saved paths and layer masks](results/size-examples.gz)

## 3 · What is an extra prediction worth?

The original comparison uses six groups of up to eight adjustments to the same frozen 4-1 parent. Each history has 96 discovery games and 32 private games from autonomous UCT 512. Three fresh teaching streams are followed by three historical USE streams with the same three parents. The second set is replication under different lessons. It does not double the number of independent parent histories. The ordinary arm substitutes extra raw observations at different offsets for the learned channels. Repetition runs the first rule once and the second seven times.

All game scores count a draw as half. A paired observation averages the two colours and the specified fixed fits on one opening. Reported intervals are paired normal 95% estimates over starts, conditional on these histories. Different studies reuse some panels. Intervals are nominal, with no multiplicity correction. The original primary comparison was reviewed versus repeated on 128 fresh, equally divided random and UCT-shaped starts against UCT 100.

| Search-free player | Fresh lessons | Historical lessons |
|---|---:|---:|
| Frozen parent | 32.23% | 32.03% |
| Ordinary growth | 48.63% | 44.53% |
| Simple repetition | 56.25% | 54.82% |
| Reviewed graph consumer | 55.99% | 55.53% |

The primary difference was **−0.26 percentage points** [−3.73, +3.21]. The replication was +0.72 [−3.15, +4.58]. Relative to ordinary growth the first difference was +7.36 [+3.26, +11.45]. At exactly 24 acquired adjustments on larger 512-start panels, reviewed beat ordinary by 6.38 and 9.64 points. It trailed repetition by 1.74 and 1.30 points. This rules out treating additional coverage as an automatic gain in playing strength.

With the graph-induced table, the initial 512-start study gave 57.81% against UCT 100, +9.36 points over ordinary growth and −0.81 points against repetition. Running that learned programme without the earlier marks or switching to the earlier PERSIST implementation gave the same **3,072 complete paths**. Enabling acquired gates in this branch reduced score by 2.72 points [0.79, 4.64] relative to its ungated counterpart.

[Primary matches](results/uct.csv) · [Equal terms A](results/larger-0.csv) · [Equal terms B](results/larger-1.csv) · [Interventions](results/interventions.csv) · [Induced programme](results/library.csv)

### Diagnostic opportunity and complete strategies

On 6,144 distinct six-empty boards with three fresh fits (18,432 board–fit pairs), the repeated policy chose an optimal move **16,137** times. Review corrected 70 and spoiled 67. Perfect hindsight choosing between just those two proposals would reach **16,207**. Taking the best move from all 12 tested base policies and edits would reach 17,000. This ceiling concerns the recorded proposals only. No selector saw these labels during acquisition. Positions with several equally good moves admit all optimal actions.

On the separate analysis of the first 1,024 uniform boards and three fits, holding the reviewed policy fixed at every later decision gained 160 complete wins over the parent and lost 98. A guarantee means victory against every legal defence, including passes. The most favourable next move alone does not suffice. [Per-position votes and counts](results/external.csv) · [Strategy ledger](results/strategy.csv) · [After each revision](results/evolution.csv)

## 4 · A useful node can be redundant

The [1044 example](decision.html) is from the promoted initial consumer in history 1. It was selected retrospectively on the first analysis set. On root 263, A7 preserves a guaranteed win and muting just that term chooses C3 and loses. On root 397 the same intervention fixes the policy, replacing H2 with D1. You can examine every reply in the interactive version. [Frozen case specification](validation.md)

On a **subsequent 32,768-root examination**, the term added 168 complete wins and lost 115 relative to muting it. Net +53 or +0.162 points [0.061, 0.262]. On 2,048 additional paired UCT 100 openings it contributed +0.76 points [0.23, 1.28]. But symbolically **1044 always equals twice 1024** on this board size. Folding its weight into 1024 preserved 132,323 integer scores and three subsequent private choices. We kept the discovery library intact. [Intervention](results/single.csv) · [Games](results/single-games.csv) · [Algebra](results/algebra.csv) · [Fold](results/fold.csv)

The broader [six-fit test](functional.md) used 2,048 paired openings. Muting the scores of persistence-dependent gated terms that required at least one gate and were not proportional to an ancestor reduced score by **1.53 points** [1.08, 1.97]. Muting terms requiring at least two gates gave only +0.13 points for keeping them [−0.21, +0.47]. Retraining with simple single-observation gates actually beat the promoted models by **2.02 points** [1.30, 2.75]. An intervention measures reliance within a player. A refit measures whether a substitute is available. [Full results](results/ablate.csv)

## 5 · Did the teacher have to come back?

The compact graph resumed learning from stored evidence alone. On 2,048 paired UCT 100 starts the first six extra rounds improved score by 0.73 points [−0.17, 1.63]. Continuing on new evidence instead of leaving the starting player unchanged improved score by 5.69 points [4.69, 6.68]. We ran a [separate matched teaching experiment](curriculum.md) on another 2,048 starts.

| After the initial six revisions | Score vs UCT 100 |
|---|---:|
| Starting compact player | 55.91% |
| Six more attempts on stored lessons | 56.82% |
| Twelve more attempts on stored lessons | 56.82% |
| Six stored, then six on first 96 new games at 512 simulations | 57.66% |
| Same with all 192 new games at 512 | 58.34% |
| Six stored, then six on first 96 new games at 1,024 | 59.30% |
| Same with all 192 new games at 1,024 | 62.13% |
| Immediate switch to new evidence for six attempts | 62.50% |
| Immediate switch to new evidence for twelve attempts | 63.52% |

The 512 labels were captured halfway through the exact same 1,024-simulation searches. All final visits matched the archive. All conditions used the same 64 new private games for the new evidence. With all 192 discovery games fixed, the advantage of deeper visits was **+3.78 points** [2.79, 4.78], positive in all three histories. The trajectories themselves were generated by the deeper policy. This compares evidence at matched positions. Training compute differs.

On 4,096 fresh six-empty boards × three fits, there were 5,215 starting guarantees. Stored-evidence learning alone added 131 and lost 90. The next stage with new evidence added 277, of which 31 recovered losses from the preceding step, and lost 206. Against the starting player the final 5,327 comprise 4,990 retained and 337 added, with 225 lost. Recovery is relative to the checkpoints we observed. No project-wide novelty claim follows. [Games](results/lesson.csv) · [Continuation](results/course-end.csv) · [Earlier restart panel](results/stages.csv)

When ordinary growth and repetition received the same extra opportunities, their scores on the matched 1,024-start subset were 53.64% and 62.87%, versus 62.92% for the acquired programme. Its advantage over ordinary growth was 9.29 points [7.82, 10.75]. Its difference against repetition was **+0.05 points** [−1.26, 1.36]. Suppressing **all** marks with the acquired weights cost 31.67 points. Substituting repeated marks cost just 0.40 points [−0.29, 1.09]. The earlier programme captured much of what the scorer could use. [Equal attempts and fixed-weight substitutions](results/depth.csv)

## 6 · Reopening a stalled search for computations

This follow-up tests offline acquisition directly. The unextended proposal operation is deterministic. Once all three private variants fail, repeating the same request gives the same three costs. The counters and pins advance but the player stays unchanged.

In all three initial fits the first rejection came in round 12. We branched there without bringing back the teacher. One branch offered the same primitives. One added 256 candidate conditions based on elementary observations. The third offered 256 conditions that use acquired consumers. Each had six rounds. Changing the menu alone left all scores and private costs unchanged. [Design](plateau.md)

* With reuse, all three fits restarted, adding 40, 40 and 48 terms. Of these, 98 depend directly on pre-stall consumers and **19 on other post-stall acquisitions**. The single-observation alternative also restarted.
* On 1,024 fresh openings, the stalled, single-gate and reuse players scored 57.18%, 58.97% and 59.25%. The reuse gain over stalling was **+2.08 points** [0.70, 3.45]. Individual gains were −2.61, +3.64 and +5.20 points. The difference from single gates was only +0.28 [−1.11, 1.68]. The [endgame comparison](results/plateau.csv) reused previously examined positions.
* A [prospective replication](replication.md) repeated the six attempts after the first rejection in three new policy curricula. Their stalls came at rounds 12, 16 and 10. All three restarted, acquiring 24, 32 and 48 terms, including nine that depended on another newly acquired consumer. Both alternative continuations reproduced from each stalled graph in separate processes.

| Frozen group on a common new panel | UCT 100 gain vs stalled | Net guarantees vs stalled | Net guarantees vs elementary gates |
|---|---:|---:|---:|
| Initial fits | +1.91 pp | +169 | +108 |
| Three new teaching histories | −0.53 pp | +110 | +47 |

The new fits scored 57.71% vs 58.24% stalled. Their paired 97.5% interval for the difference was [−2.06, +1.00] points. The advantage against elementary gates across 8,192 roots × three new fits was +0.19 points [−0.07, +0.45] at 97.5%. **Neither replication criterion passed.** Against stalling the new fits still gained 425 complete wins and lost 315. This qualifies a narrow endgame benefit and leaves sustained competitive transfer open. [Programme sizes](results/discovery.csv) · [Paired matches](results/replica-games.csv) · [New endgames](results/replica-proof.csv)

### Can the new computations do something the old ones could not?

[Try three independent choices](interaction.html). In replication history 1, term 1060 helped acquire 1354, which helped acquire 1426 after the teacher was disconnected. Take the 46-ply prefix from source game 95. Choose A1 or E1, then A8 or H2, then B7 or E2. All eight histories are legal. In every case White can play C1 or F1.

Every observed square, including any permanence mark, depends on at most one of these three choices on this set. Every component of an original single or paired feature therefore ignores at least one choice. Take the F1 minus C1 score adjustment on each board. Sum with alternating signs according to the parity of the three choices. Each original component cancels in pairs. **Every possible fixed weighted combination of the 1,056 features gives exactly zero.** Term 1426 contributes 28,488 millionths to the first margin and zero to the other seven. The full adjustment has the same nonzero signed sum.

We found examples in five of six fits. The bounded search found no example for the other fit. A second rules implementation reconstructed the histories, checked both moves, all original features, each term and the integer sums. The reopened graph reproduced all 40 margins. This is an exact expressibility result about these score corrections on reachable inputs. It does not establish a different ranking, superiority over all conditional methods, or that an entire policy needs these terms. [Witnesses](results/differences.json) · [Native pins](results/graph-cubes.csv) · [Finite-difference check](difference.py)

On a separate 32,768-position examination, muting only the scores of post-stall terms directly gated by another post-stall acquisition preserved upstream activation. Keeping them changed 4,099 first moves, gained 889 guaranteed wins and lost 675. Net **+214 across 196,608 board–fit pairs**, +0.109 points [0.070, 0.148]. Initial fits accounted for 189 of those gains net. Replication fits contributed 25 net [+0.025 points, interval −0.029 to +0.080]. The stricter subset requiring two conditions without an ancestor multiple gave +152 in the initial fits and −17 on replication. Different training histories can change the practical value of a genuinely expressive distinction. [Prespecified follow-up](nesting.md) · [Results](results/nested.csv)

### Does that second use improve complete games?

In the [final paired experiment](results/final.csv), six frozen fits played four variants against UCT 100 on 8,192 further openings, both colours. There were **393,216 games**. Half of the starts came from 16 random plies and half from 24 plies with UCT shaping. The primary contrast isolates the scores of terms that directly use another discovery made after learning stalled. The muted copy retains the same terms and activation paths. Differences below are percentage points with paired 95% intervals over openings.

| Teaching histories | Full score | Muted score | Contribution of later dependencies | Full vs stalled | Full vs elementary gates |
|---|---:|---:|---:|---:|---:|
| First three | 59.55% | 59.00% | +0.55 [+0.24, +0.87] | +2.00 | +0.92 |
| Three new | 57.84% | 57.86% | −0.02 [−0.29, +0.25] | +0.41 | −0.36 |
| All six | 58.69% | 58.43% | **+0.27 [+0.06, +0.48]** | +1.20 | +0.28 |

The average contribution is positive on this fixed set of players. Three individual effects were positive and three negative. The largest came from a single original fit (+1.33 points). The combined advantage over elementary gates includes zero [−0.06, +0.63]. On the three newer fits even the comparison with stopping at the original stall includes zero [−0.07, +0.89]. The larger opening panel confirms that some players benefit from their dependencies. The evidence for a repeatable advantage across teaching histories remains weak.

## 7 · Can it improve the established player?

The early experiment measured improvement from a deliberately weaker parent. We did not replace the stronger frozen VALUE player. In the initial 128-start panel VALUE scored 67.06% against UCT 100 to the reviewed learner's 55.99%. On 64 paired starts against Edax level 1 they scored 20.57% and 13.67%, respectively. Treat Edax here as a small pilot. [Opponents](results/rivals.csv)

A separate two-candidate extension of VALUE using the stronger 1,024-simulation lessons scored 69.63% for repetition, 67.19% for review and 68.20% for promotion, against unmodified VALUE's 68.39%. All three paired intervals included zero. In a [second experiment](wide.md) the learner could adjust **every legal move**. We preserved the initial VALUE choice by swapping the leading scores when its original judgement switches candidates. All new consumers had six rounds on the same 192+64 examples. On 512 more starts, VALUE scored 66.91%, ordinary 65.12%, repetition 67.69%, review 66.42% and newly induced 65.97%. Induced minus VALUE was −0.94 points [−2.84, +0.95]. Its new adjustments did reach beyond the leading pair on 15,076 of 250,093 batched queries. Those queries include states reached by other arms. [Two-candidate test](results/strong-play.csv) · [All moves](results/wide.csv)

The [stronger opponent check](ladder.md) used 512 paired openings per simulation budget. Both budgets used the same starts and 14 fixed competitors, 43,008 games per budget. Each Zero player chose moves without search. The named budget is the opponent's.

| Player | UCT 300 | UCT 1,000 |
|---|---:|---:|
| 4-1 parent | 21.22% | 11.64% |
| Ordinary | 34.38% | 18.99% |
| Repetition | 41.55% | 26.30% |
| Reviewed | 40.17% | 24.40% |
| Newly induced | 40.36% | 25.37% |
| Newly induced with later teaching | 45.87% | 29.04% |
| VALUE | **52.07%** | **33.82%** |
| VALUE with two-candidate repetition | 50.83% | 32.91% |
| VALUE with two-candidate review | 48.99% | 32.31% |

The later induced learner trailed VALUE by 6.20 points [−8.45, −3.95] against UCT 300 and 4.79 [−6.80, −2.77] against UCT 1,000. The review extension cost VALUE 3.08 points against UCT 300. [All UCT 300 arms](results/tough-300.csv) · [All UCT 1,000 arms](results/tough-1000.csv)

## 8 · Storage, execution and restart

The [137-node checkpoints](results/restart.csv) occupy 443,580–490,575 bytes compressed. They preserve the move-learning state, including the observations, base scores, visits, table and proposal library. Only the larger repositories preserve full discovery provenance. The compact graph is sufficient to continue on the saved curriculum. Fresh game input still requires the observer and base scorer.

All three compact graphs reproduced every private choice of their source after six additional attempts on the same data and another six on fresh evidence. The expanded and compact endpoints agreed on **396,969 integer action scores**. The initial export separately passed 97,664 score comparisons. With and without initial marks, all **12,288 full replay paths** in the paired stages test matched. In a second check, two different working directories received just a learner executable and an evolving database. No teacher was required.

Compaction increased the number of rounds required for some late positions. [Generating a bit-parallel kernel](compile_v.py) from the acquired rows changed this. The emitter translates each allowed neighbour set into shifts and masks. It does not include a fitted board diagram or a handwritten stability rule. Across 103,040 board checks, including 65,536 arbitrary occupancy pairs, all masks matched. On legal tests all 489,243 compared action scores agreed. Counts include different fits on common boards.

| Later consumer, process CPU per decision | Seeded interpreter | Unseeded interpreter | Compiled from rows |
|---|---:|---:|---:|
| Mixed 16- and 24-ply positions | 3.57 µs | 3.56 µs | 3.17 µs |
| Six empty cells | 2.46 µs | 4.20 µs | 1.25 µs |

Each number averages the three fit medians, with 18 repetitions rotating execution order over 512 positions per phase. The compiled kernel saved about 11% and 70% against the unseeded interpreter. A second timing pass gave similar reductions. These are within-run comparisons of full Rust move selection, excluding compilation, graph loading, process start and IPC. CPU estimates are machine specific. [Kernel](results/packed.rs) · [Parity](results/compile-check.csv) · [Timing](results/compiled.csv) · [Repeat](results/compiled-check.csv) · [Separate per-board timing](results/cpu.csv)

## 9 · Bounded transfer

We used the same graph proposal and qualification machinery in an isolated Connect Four repository. It received landing-site observations, the frozen game's own scores and archived autonomous visits. No Othello predicate or weight was transferred. Games 0–95 were for fitting, 96–127 private and 128–191 held out per stream. Assessment excluded previously seen positions including reflections. On 3,155 eligible held-out roots, leading-visit agreement was 1,192/3,155 for the parent, 1,372 for local pairs, 1,385 for atomic gates and 1,407 for reuse. This establishes an offline transfer test of the optimiser. It does not establish a competitive gain. No new championship, reserved openings or external solver teacher were used. [Per-stream outcomes](results/c4.csv)

## 10 · What to do next

The clearest acquisition result is that a prior programme lets a graph learn an executable replacement which can subsequently run without those earlier inputs. The strongest expressibility result is a reachable three-way interaction. Each is more specific than a general claim of cumulative intelligence.

The practical bottleneck is qualification. The same revision rule can improve held-out visit loss and endgame guarantees without making the strongest player better. In the next experiment keep the representation and VALUE frozen. Compare the private visit-loss criterion with a separate private test of complete continuations on independent autonomous games. Evaluate on new teaching histories before increasing opening counts again. Keep exact defence trees external and report both recovered capabilities and irreversible losses. A larger number of openings reduces uncertainty about a frozen player. It cannot remove variation across learners.

## Verification and resource limits

The [reproduction guide](reproduce.md) maps CONSUME-001 through 010 to the underlying measurements. The release library suite passed 38 tests. The four interactive exhibits passed browser checks at desktop and phone widths. The independent rules replay checked 479,232 archived games in the ablation, restart and teaching comparisons. A further 393,216 archived final game paths reproduced the saved results byte for byte, for 872,448 games checked across these panels. The statistical audit independently rebuilt the paired comparisons from the final outcomes. The file manifest covers the local sources, protocols, exhibits and results in this directory. Rebuilding the learner also requires the upstream Zero sources and earlier evidence described in the guide.

The research used up to two low-priority CPU worker groups on the shared Mac. The guard pauses work under contention. From 13:50:45 through 15:17 UTC on 30 December 2026 it logged 73 pause records, at least 91 GiB free disk, normal memory pressure and up to 711 MiB resident for a sampled group. Instantaneous total memory can exceed these sampled figures. About 947 MiB of local scratch was retained in the ignored `work/consume` directory for reproduction. No GPU training was used.
