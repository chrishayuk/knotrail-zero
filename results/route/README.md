# When should Zero switch?

[Try the switches and the term 176 repair](case.html) · [Protocol](protocol.md) · [Players](players/) · [Sealed results](sealed.txt) · [Original strategy study](../capability/README.md)

**Combining two policies can produce a win neither can guarantee alone. The three demonstration wins do not establish that the timing had to be learned.** The same switch at 24 stones recovers all three. The more precise intervention on computation 176 worked on every target strategy, then lost ground on independent positions.

The single sealed evaluation of six training histories found five wins for the hierarchical player on which both source policies could be defeated. It lost ten reference guarantees. No tested architecture met the joint retention, acquisition and playing-strength criteria in both cohorts.

## ROUTE-001 · How much did learning the switch add?

Keep the selected early policy and the step-100 reference fixed for each seed. Switch to the reference when the number of stones reaches a threshold. The learned thresholds were 24, 24 and 20 in histories 101–103, then 28, 20 and 28 in histories 1–3. We compare those choices with the preset midpoint 21, a switch whenever any column is full, eight deterministic random assignments of boards to policies, and the exact mean over ten uniformly sampled thresholds. The random assignments are fixed functions of the board so they can be exhaustively verified.

| Switch at step 500 | Original A/B kept + new | Second A/B kept + new | Original points | Second points |
|---|---:|---:|---:|---:|
| Early only | 40 + 18 | 52 + 45 | 36.63% | 40.35% |
| Reference only | 71 + 0 | 80 + 0 | 30.60% | 37.76% |
| Random by board, mean | 44.50 + 8.25 | 54.13 + 9.88 | 33.41% | 38.56% |
| Uniform threshold, mean | 60.6 + 6.3 | 69.3 + 12.8 | 35.62% | 39.05% |
| First full column | 71 + 1 | 76 + 2 | 36.18% | 38.83% |
| Fixed 21 | 71 + 1 | 77 + 1 | 36.61% | 39.03% |
| Learned handoff | 71 + 3 | 68 + 11 | 36.605% | 39.29% |

On the 1,200 other open roots C–F, fixed 21 retained 138/140 and 199/202. The learned handoff kept 132/140 and 177/202. This comparison isolates the switch conditional on the already selected pair. The early expert itself was selected jointly with the original threshold. It would take a separate study to attribute the full effect of selecting the experts.

| Showcase position | Winning thresholds among 4, 8, …, 40 | Fixed 21 | Learned |
|---|---|---|---|
| 101 · A9 | 24 | Refuted | Win |
| 102 · A255 | 24, 28 | Refuted | Win |
| 103 · B224 | 20, 24 | Win | Win |

**24** was identified after this sweep. It costs seed 103 three original A/B guarantees relative to its learned threshold. The [viewer](case.html) runs the policies and the proof on your machine. Try Early only and Reference only, follow each refutation, then select Combined or Fixed 24 and choose any defence. The verification search runs outside the player.

## ROUTE-002 to 004 · Can one weight serve opposing strategies?

We grouped terms that changed exactly the same training guarantees in the same direction when removed individually from the joint fit. Among 325 terms in 80 multi-term groups, removing an entire group reproduced the exact individual outcome changes in only 40 groups. Another 36 kept the shared effects and changed additional outcomes. Four failed to preserve the whole shared effect. This evidence measures interactions on a finite sample. Group identity has yet to establish that a group implements a reusable strategy.

For seed 101 we took the 21 roots on which zeroing term 176 changed the guarantee. At each root either the intact player or its ablation wins against all replies. Follow that winner through every possible reply and collect only positions where the two policies disagree. This yielded 203 labelled decisions on 199 distinct boards. The labels describe whether to disable 176. They come from self-play roots and the players' verified outcomes. No externally solved move enters training.

A decision tree learned five tests. A test is true when the corresponding learned template fires at any legal move. The fitted rule disables 176 when any of these holds.

- Template 296 fires.
- Template 271 fires and 94 does not.
- Neither 296 nor 271 fires, 210 fires and 48 does not.

The [executable player](players/101-100-term.zero) changes just one weight between its leaves. It holds no board lookup table. In the viewer select **Term intervention**, then **Learned activation** to follow the tests.

| Seed 101 | Intact joint fit | Always off | Learned activation |
|---|---:|---:|---:|
| Affected training strategies | 18/21 | 3/21 | **21/21** |
| Other training strategies | 29/38 | 29/38 | 29/38 |
| Previously examined A/B | 30 | 19 | 27 |
| Other open panels C–F | 69 | 57 | 66 |
| Sealed population | **26** | 19 | 22 |
| Search-free points vs MCTS 100 | **36.52%** | 33.25% | 35.16% |

Fitting again with one affected root omitted retained 15/18 and recovered 1/3, or 16/21 in total. Some continuations overlap. Roots 31 and 32 share three disagreement boards, and 48 and 49 share one. The one recovered omitted strategy was root 32. On the sealed set the rule lost four intact guarantees and gained none. The gain on training examples is genuine and the rule did not generalise reliably.

## ROUTE-005 to 008 · Can a small region replace a second player?

The two source policies use the same ordered template prefix. Store one copy of each template and select its weight before summation. Absent terms have weight zero. The exact version matched all 1,536,000 archived board decisions, all 43,200 open root checks including witnesses and call counts, and the original match records for both opponent streams.

For a smaller region, rank groups by how much switching their weights changes individual move scores across legal actions in up to 2,048 eligible historical boards. For each term use squared weight change times p(1−p), where p is the fraction of legal moves matching it. Sum over boards and average within a group. This cheap estimate ignores covariance and strategic outcome. Select whole groups up to 32 alternate weights. The hierarchical variant first checks the phase, then learns which existing template best separates two useful early regions, requiring at least 64 sample rows per side. Only one early region executes. The random control draws the same number of individual alternate weights as the single region.

| Step 500, mean over six deployments | Serialized bytes | Compiled bytes | CPU µs/move | Original points | Second points |
|---|---:|---:|---:|---:|---:|
| Original two policies | 36,455 | 423,739 | 2.28 | 36.605% | 39.29% |
| Exact shared dictionary | 27,143 | 226,384 | 2.30 | 36.605% | 39.29% |
| Random region | 19,777 | 225,189 | 2.28 | 30.87% | 38.37% |
| Single learned region | 19,494 | 222,321 | 2.27 | 31.27% | 37.38% |
| Hierarchical regions | 19,748 | 222,385 | 2.37 | 32.08% | 37.38% |
| Unmodified sleep | 23,276 | 258,780 | 2.63 | 36.25% | 36.50% |

The exact dictionary reduced compiled payload by **46.6%** and text storage by **25.5%**. It did not improve speed here. Compiled sizes count logical data including predicate rows and weights, excluding allocator slack, outer player handles, training history and ledgers. The current compiler reserves space for alternative weights even on unchanged terms. Timings are descriptive means of per-stream measurements on a shared machine. Direct play uses no simulations. Each main method played 28,812 games per cohort, all 2,401 four-move sequences in both colours and two opponent streams against MCTS 100. Draws count half. The full [match ledger](matches.txt) contains 1,642,284 games including controls and repeats.

### Persistence across the archived histories

Each cell gives **original guarantees retained / total guarantees** across open A–F. These are seed-position identities, with a separate player for each seed. A step is a generation of the earlier wake and sleep study. Each checkpoint reconstructs the policy from that date. These are retrospective comparisons with matched archived experience. The new routers did not generate future self-play.

| Cohort and method | 100 | 200 | 300 | 400 | 500 |
|---|---:|---:|---:|---:|---:|
| Original, full handoff | 211/211 | 206/212 | 199/209 | 192/213 | 203/214 |
| Original, hierarchical | 211/211 | 209/212 | 203/214 | 187/206 | 205/212 |
| Second, full handoff | 282/282 | 274/283 | 268/283 | 260/277 | 245/273 |
| Second, hierarchical | 282/282 | 276/283 | 271/272 | 259/263 | 254/277 |

Only 180/211 and 236/282 original hierarchical guarantees survived at every sampled date. There are no checks between dates. At 500 the hierarchical router narrowly exceeded 90% retention in both open cohorts, while the second cohort lost five net guarantees. There is no sustained acquisition result.

## ROUTE-009 · Sealed qualification

On 28 December 2026, after [freezing](freeze.sha256) the players, code and protocol, we drew 600 unique forced-win roots from the repository's reserved Sealed tactics population. We excluded recorded training boards, repair roots and decisions, previous examination panels and reflections. This cannot exclude every transient search node or shared continuation. No evaluation roots or solver labels entered the fit. This population has now been used. Further confirmatory work needs a fresh holdout.

The ordinary verifier and a second implementation agreed on all 99,000 checks including controls. The second uses its own bitboard transitions, terminal checks, reverse reply order and transposition cache. Both use the same frozen policy. This was a local evaluation on independently held-out positions. It has no independent external operator.

| Cohort and method | Retained | Lost | Added | Total | Added wins neither source guaranteed |
|---|---:|---:|---:|---:|---:|
| Original, fixed 21 | 59/61 | 2 | 0 | 59 | 0 |
| Original, learned handoff | 58/61 | 3 | 2 | 60 | 1 |
| Original, random region | 61/61 | 0 | 2 | 63 | 2 |
| Original, single region | 60/61 | 1 | 2 | 62 | 2 |
| Original, hierarchical | **60/61** | 1 | 1 | 61 | 1 |
| Second, fixed 21 | 77/80 | 3 | 0 | 77 | 0 |
| Second, learned handoff | 71/80 | 9 | 2 | 73 | 0 |
| Second, random region | 75/80 | 5 | 1 | 76 | 1 |
| Second, single region | 73/80 | 7 | 3 | 76 | 3 |
| Second, hierarchical | **71/80** | 9 | 4 | 75 | 4 |

All four new second-cohort hierarchical wins were on seed 3, which also lost eight guarantees. The other two seeds added none. The single region passed 90% retention in both cohorts and still fell short on net growth and play. Even random weight changes can create new guaranteed outcomes. Seeing a new guarantee proves that the behaviour is possible. Determining whether the learned grouping is useful requires beating these controls consistently.

## Reproduce and inspect

From the project root, run the following checks. The open proof ledger stores one W or F per root in the order of [A–D](../capability/roots.txt) then [E–F](../capability/more-roots.txt). The sealed ledger contains aggregates only.

```sh
shasum -c results/route/freeze.sha256
python3 scripts/route-audit.py
node scripts/route-viewer-test.js
cargo run --release --bin zero -- route --stage play --seed 101 --method tree --moves 4342
cargo run --release --bin zero -- route --stage play --seed 101 --step 100 --method term --moves 4342
```

The [open runner](../../scripts/route.sh) needs the local STRATEGY archives and writes a fresh output directory. It omits sealed evaluation. To regenerate only the offline viewer, build the earlier capability database if missing, then run `python3 scripts/capability-case.py results/capability results/route`. Each direct player needs only its own file. The records in [term.txt](term.txt) refer to self-play roots. [disagreements.txt](disagreements.txt) lists the decisions that supplied the labels.
