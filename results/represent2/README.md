# Zero III · What can Zero learn from what never happens?

[Inspect two learned rules on actual boards](inspect.html) · [Run the study](reproduce.md) · [Methods](methods.md) · [Frozen roster](roster.json) · [All fits and costs](learning.csv) · [Verification](validation.md)

**The same evidence supported much stronger Direct play.** Searching for combinations of cells that never occur in unfinished games yielded three patterns. They describe every way the game ends in a win. Zero reused them as inputs to learned numerical scores and learned two short decision rules. On a new examination the preselected non-neural student scored **88.84% on consequential decisions, 90.66% on the public solver benchmark and 41.70% against ARENA Direct**. No inference search. All three initial targets were reached as point estimates. None of the stretch targets was reached. The student still lost the match.

The distinction between this diagnostic and autonomous play matters. **The principal student learned with perfect outcome labels.** On the same six-ply openings, a separate compact student trained from Zero's own searches and game outcomes scored **33.94%**. No student was installed in Zero, Arena or a competitive benchmark. The 256 confirmation openings were excluded. All results below concern this implementation and these populations.

## What changed the conclusion

The starting checkout was 0cb3420, a verified successor of e279a75. It already included [REPRESENT-001 through 010](../represent/README.md). Those experiments had beaten the earlier 77% accuracy on some panels, but their best tested score against ARENA Direct was below 33%. The earlier whole-board recursive model reached just 11.13%. We preserved that study. This run extends it with [011–016](protocol.md) and follow-ups through 030.

The earlier 3,581 consequential positions were used for development. We selected one model by that accuracy, breaking ties by size, then [locked it and the controls](players.sha256) before assessment. The supervised students received the same 35,691 positions with unequal legal outcomes, each also reflected, drawn from 3,072 games in three training histories. The ranking objective prefers any optimal action to each inferior alternative, sharing unit weight within a decision. The solver supplied the labels. It was never called to play a move.

### Championship and assessment

All values are percentages except guarantees, bytes and time. A guarantee means the frozen policy wins against **every legal defence** on one of 855 late, winning boards with no immediate finish. The 512 six-ply opening pairs were fresh for the primary comparison. Every match used both colours. The fresh boards come from three separately generated trajectories per opening. The matches and the fresh board examination therefore share opening identities. Neither is a replication of the other.

| Frozen student | Fresh 5,473 | Public 6,705 | ARENA Direct | MCTS 100 | Guarantees | Bytes | CPU µs |
|---|---:|---:|---:|---:|---:|---:|---:|
| Earlier local joint refit | 78.15 | 74.17 | 24.71 | 48.39 | 537 | 264,192 | 11.36 |
| Matched raw, 512 × 6 inputs | 78.77 | 72.01 | 28.56 | 53.22 | 541 | 8,395,299 | 70.35 |
| **Primary, 512 × 6 with rules** | **88.84** | **90.66** | **41.70** | **73.93** | **738** | **8,395,340** | **70.28** |
| Conditional tree with rules | 88.93 | 90.89 | 41.75 | 78.17 | 760 | 525,319 | 357.32 |
| Compact mixed lookup with rules | 88.47 | 90.41 | 41.89 | 79.35 | 759 | 264,523 | 38.08 |
| Three-input lookup without rules | 86.95 | 87.50 | 38.18 | 73.68 | 730 | 67,390 | 30.16 |
| Small neural control | 81.53 | 76.70 | 34.03 | 63.96 | 550 | 228,412 | 275.89 |
| Same network, mirrored scores | 83.39 | 78.96 | 38.53 | 72.90 | 600 | 228,412 | 536.49 |

[All matches](games.csv) · [Paired contrasts](contrasts.csv) · [Public and fresh outcomes](accuracy.csv) · [Costs](cost.csv) · [Assessment design](examination.md)

The primary won 390, drew 74 and lost 560, scoring 41.70% (95% interval 39.05–44.35). The **prespecified paired gain was 16.99 percentage points** over the earlier refit (13.57–20.41). Removing every pair where either player's subsequent game touched a fitting board left 455 pairs and a gain of 16.87 points. That sensitivity analysis conditions on behaviour. Against the matched raw model the gain was 13.13 points (9.81–16.46). Two refits on the same data gained 11.82 and 10.45. Their mean with the original was 11.80 (9.41–14.19). This measures variation across openings conditional on three fits.

The [fresh estimate](fresh-intervals.csv) was 4,862/5,473 (87.90–89.77%). ARENA Direct scored 87.94% on these boards. The paired gap of +0.90 points spans zero (−0.12 to +1.91). On the established public set the student answered 6,079/6,705 correctly, with [375 wins and 322 losses](changes.csv) in paired disagreements with ARENA. That benchmark has been used previously. Small differences between the leading entrants do not establish a ranking. The primary remained the primary after seeing the other results.

Intervals for games use the mean of the two colour scores per opening, with a draw worth half. Board intervals use a ratio of totals with standard errors clustered by opening. Both use 1.96 standard errors. Only the nominated contrast was primary. Remaining intervals are descriptive, without adjustment for multiple comparisons. An observed score above 40% does not establish a population lower bound above 40%.

## The computation that transferred

1. Take each side's occupied cells on the last sampled unfinished board of each game. Earlier occupied cells persist. The discovery algorithm receives no labels, line detector, target length, direction or opening advice. It does get the board geometry, translation, horizontal reflection, and a hypothesis class of sets of two through six same-colour cells. The initial sampling of training boards was informed by the solver.
2. Enumerate 1,296,603 inequivalent sets. Keep combinations that never occur even though **every way of removing one cell** occurs frequently. On 2,938 usable games, 18,009 combinations were absent. Three passed the support criterion. Their hexadecimal masks are `f`, `1010101` and `1020408` in the diagnostic eight-bit row encoding. They generate the 69 horizontal, vertical and diagonal placements. The cutoff was chosen after the first counts, then held fixed.
3. For each placement, count both sides' pieces and the legal landing cells. Pool by cell, share across translations and reflected observations, and let the learner select which counts and combinations matter. The compact model can also count pairs of placements meeting at another vacant cell. Conditional execution is learned separately from the ranking weights.

[Discovery protocol](discovery.md) · [Enumeration](discovery.csv) · [All reported orbits](mine-full.csv) · [Random replications](replication.csv) · [Terminal audit](endings.csv)

Each original history independently recovered the same three shapes. So did three new streams of 3,072 uniform random games, eliminating reliance on solver-based sampling for this result. Shuffling cells yielded none. On another 4,096 games, a separate referee checked 418,208 legal placements from ply six on. Exactly 25,616 completed a winning pattern and 392,592 did not. No mismatch. These are dependent observations, and absence alone is not proof. A separate exhaustive geometric check established identity to the game's 69 winning segments after discovery.

**An inspectable example** is the [two-line program](gate-spread-0.txt). At address 498 a positive count selects candidates that complete a placement for the mover. If none exists, address 246 tests the reverse roles. The learned bit mask 14 admits counts 1–3, after clipping. Otherwise use the original readout. On `061625` (zero-based columns) the first rule selects column 3. On `06162` the other side has the same opportunity, so the second rule selects column 3. [The offline inspector](inspect.html) shows measured examples, including later defences. The human interpretation and [proof](proof.md) were written after the fits. Neither teaches the model.

### Did the relationships generalise beyond the rules?

A [crossed experiment](factorial.md) held the readout seed, number and arity of tables, reflection averaging and two predicates constant. We swapped the scoring inputs, and independently switched the predicates on and off. Results average three fitted seeds on each opening before computing intervals.

| Score inputs | Rules | Fresh | Public | ARENA | Mean guarantees |
|---|---|---:|---:|---:|---:|
| Raw | Off | 78.31% | 71.91% | 28.69% | 528.0 |
| Raw | On | 88.18% | 89.33% | 38.30% | 662.7 |
| Relational | Off | 84.22% | 81.54% | 37.86% | 673.3 |
| Relational | On | 88.93% | 90.50% | 40.49% | 740.3 |

The score representation alone added 9.16 points against ARENA. The prefix alone added 9.60. Together they added 11.80. The interaction was −6.97 (−8.32 to −5.61). With both sides using the same rules, relational scoring added 0.74 points of fresh accuracy (0.06–1.43) and 2.20 match points (−0.03 to 4.43). **Most of the apparent head-to-head benefit overlaps.** A raw scorer with these rules still uses the discovery in its prefix. [Per-seed outcomes](factorial.csv) · [Paired estimates](factorial-mean.csv) · [Turnover](factorial-changes.csv)

When all placements were disconnected after fitting, fresh accuracy fell 34.33 points. Removing only the horizontal family cost 10.62 points. Removing the paired counts from the conditional model cost 2.08 points, with 34 guarantees lost and 26 gained. Disconnection is an intervention on a model that expects those inputs. The matched refits are the more informative test of whether the representation helps learning. [Interventions](impact.csv)

### How much did wider observation or more interactions buy?

In the [development sweep](ranking.csv) we considered 230 distinct configurations, many sharing the same weights. The winner answered 3,159/3,581 correctly. These comparisons explain our selection and are subject to selection bias.

* Holding the 256 four-input tables and reflected readout fixed, a raw radius of three scored 85.76%. Increasing the radius to four and six yielded 85.40% and 85.37%. Absolute board inputs and candidate coordinates yielded 73.28%. The larger field of view alone did little. [Relative control](first.csv) · [Alternatives](spatial.csv)
* With the discovered counts, allowing one, two, three, four, five and six inputs per table yielded 83.94%, 85.45%, 86.37%, 86.48%, 86.29% and 86.51%. Increasing table width beyond three expanded the score arrays rapidly for very little development gain. These sizes have different slot budgets. [Input counts](arity.csv)
* On the fresh test, averaging the four-input scorer over both orientations increased accuracy from 83.04% to 84.94% and guarantees from 660 to 699. Median inference time rose from 16.53 to 33.07 µs. Both runs used the same weights, trained on both orientations. [Shared versus single view](learning.csv)

The prespecified winner and the conditional tree differed by **one development decision**. We did not swap them after inspecting the independent scores. The compact fit is the practical candidate for future research, with no implication that it won an independent model selection contest.

## What the neural comparison really shows

The 32-channel, three-block residual network received exactly the same masks, mirrors and per-board ranking weights, with a separate optimiser and 24 passes. The mirrored control uses two evaluations of the same weights. The primary gained 5.44 points of fresh accuracy over it (4.29–6.60) and 3.17 match points (−0.31 to 6.66). The latter is a comparison of their respective scores against ARENA. The public set and ARENA did not train either player. No neural signal flowed into Zero.

On the **3,616 fresh consequential boards on which neither rule fired**, the primary got 83.10% and the mirrored neural control got 84.62%. On the remaining 1,857, the primary got every answer right. In particular, on the 1,295 available immediate finishes the mirrored network got just 970. [Breakdown by applicability](applicability.csv)

In a retrospective [neural-only control](same-prefix.md), the same learned prefix followed by the mirrored network reached **89.84% fresh, 90.78% public, 43.75% against ARENA and 704 guarantees**. Its fresh advantage over the primary was 1.00 point (0.22–1.79), while its match difference was +2.05 (−1.35 to 5.45). The single-orientation network with the prefix scored 40.19%. These are hybrid diagnostics. They show how much the answer depends on the short program. They do not establish architectural superiority. [Hybrid results](prefix.csv)

## What limits playing strength now?

Across the 1,024 primary games, audit every chosen move with the independent solver after play. Each loss of one win/draw/loss level costs half a point. Either party can give points back later. We checked that the value transfers reconstruct each game's outcome exactly. The primary surrendered 654 points and received 569, leaving a deficit of 85 points. On the 11,388 consequential turns of these games, querying both players on the same boards gave 84.93% for the primary and 85.51% for ARENA.

| Stones before decision | Given away | Received | Net points |
|---|---:|---:|---:|
| 6–11 | 207 | 203.5 | −3.5 |
| 12–19 | 277.5 | 230.5 | −47 |
| 20–25 | 120.5 | 88 | −32.5 |
| 26+ | 49 | 47 | −2 |

**79.5 of 85 net points were lost at plies 12–25.** Where the two predicates applied, Zero conceded no points. Where neither applied it conceded 106.5 more than it received. This identifies where to investigate. It does not estimate what a replacement would score on different trajectories. [Exact ledger](balance.csv) · [Phase breakdown](consequences.csv) · [Counterfactual choices](match-accuracy.csv)

A further offline audit bounded every action through horizons 1–10, using only terminal outcomes and leaving unfinished frontiers unresolved. At ten plies, only 24 of Zero's 899 errors were strictly refuted, accounting for 20.5 of 654 points. Another, weaker signal flags 341 selections as provably losing while an alternative remains unresolved or better. Of those, 246 were actually optimal because every move lost. Short refutations help with a small fraction of these mistakes. A missing refutation is weak evidence for a good move. [Protocol](depth-audit.md) · [Results](bounds.csv) · [Paired effects](bounds-net.csv)

## How much knowledge can coexist?

The distinction between fitting and simultaneous feasibility survived the architecture change. On 274 consequential members of the old 618-case diagnostic, the single-orientation raw lookup could express exactly 271. Three disjoint contradictory pairs provide an upper bound and a checked integer assignment attains it. The ordinary fit achieved 225. With pooled neighbourhood counts, a constructive assignment satisfied all 274, while the ordinary fit achieved 240. These are properties of specific address dictionaries on training examples.

At full scale the raw four-input scorer exhibited 132 pair contradictions, with 72 disjoint. The comparable relational scorer had five, with three disjoint. That bounds their respective maxima at 71,310 and 71,379 of 71,382 oriented examples. The ordinary single-orientation fits achieved 64,744 and 67,848. **The large-scale optimum is unknown.** More distinctions remove demonstrated conflicts but do not explain the entire fitting gap. The upper bounds are for unshared address arrays, not the mirrored executable. [Capacity by size](capacity.csv) · [Older pairs](prior-pairs.csv) · [Conflicting boards](prior-witnesses.txt) · [Witness checks](witnesses.csv)

### Learning curve at fixed capacity

Both columns use 256 four-input tables, identical mirrors and scoring procedure, no prefix. Each point is a separate fit to the first N games of each history. The geometry learner also restarts. Transfer is measured on the same 5,473 consequential boards throughout.

| Games per history | Oriented rows | Shapes | Raw fit | Relational fit | Raw fresh | Relational fresh | Relational guarantees |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 8 | 570 | 1 | 100% | 100% | 58.93% | 64.81% | 289 |
| 32 | 2,048 | 3 | 100% | 100% | 65.81% | 78.49% | 554 |
| 128 | 8,550 | 4 | 99.13% | 100% | 72.57% | 79.94% | 578 |
| 512 | 35,770 | 3 | 93.67% | 98.58% | 78.88% | 83.67% | 653 |
| 1,024 | 71,382 | 3 | 91.40% | 96.03% | 82.13% | 84.94% | 699 |

The extra five-cell pattern at 128 was contradicted by 16 subsequent sampled boards. Its first recorded violation was game 237 in history 301002. The number of retained patterns fell from four to three while transfer improved. This is one observed simplification under refitting. Its causal contribution is unknown. [Counterexamples](contradictions.csv) · [Splits](splits.csv) · [Learning curves](learning.csv)

* Fitting each history separately gave 82.22%, 82.53% and 82.04% fresh with shared counts versus 78.42%, 75.10% and 77.96% raw. Eight further disjoint small training blocks all favoured shared counts. The respective means were 77.23%, 64.42% raw, and 61.22% for the single-orientation neural control. Reducing neural batch size and mirroring improved that control to about 65%. The blocks share three parent histories and a common test panel. [Block results](block-summary.csv) · [Neural sensitivity](steps.csv)
* The primary scored 92.48% on random trajectories, 87.98% on rollout trajectories, 87.19% on Guided trajectories and 83.05% on the six-ply roots. On reflected boards all 4,862 original correct decisions stayed correct, but only 5,279/5,473 chosen moves mirrored exactly. Leftmost ties can change the action identity. [Populations](accuracy.csv) · [Reflection](reflection.csv)
* Permuting optimal labels within legal columns gave 71.71% fit and just 40.00% fresh. Shuffling the geometry under true labels yielded 72.74% fresh and 17.14% in matches. A comparison between competing moves reached 85.99% fresh and 33.45% against ARENA, costing 319 µs per decision. More machinery did not ensure better play. [Negative controls](negative.csv) · [Spatial](spatial.csv) · [Feature combinations](linked.csv) · [Order](arity.csv) · [Conditional programs](condition.csv) · [Candidate pairs](duels.csv)
* Allowing outputs of earlier tables into later ones gave 83.24% development accuracy with executed depth one and 75.48% at actual depth 49 after refitting. At the latter point 119 earlier sources were reused. These tests revisit the specific greedy quantised architecture. The useful composition in the new models is a shared count of observations over discovered sets, followed in some arms by counts over pairs of sets. The learner chooses the subsets, addresses, conditions and weights within supplied operators. We did not demonstrate invention of the pooling operator itself. [Depth audit](depth.csv) · [Earlier recursion interventions](../represent/README.md)

### Strategy preservation

| Change on the same 855 roots | Before | Retained | Lost | Added | After |
|---|---:|---:|---:|---:|---:|
| Local refit to primary | 537 | 523 | 14 | 215 | 738 |
| Frozen Direct to primary | 553 | 513 | 40 | 225 | 738 |
| Primary readout plus its two rules | 676 | 676 | **0** | 62 | 738 |
| Compact mixed readout plus its two rules | 704 | 704 | **0** | 55 | 759 |
| Frozen Direct plus the autonomous filter | 553 | 553 | **0** | 135 | 688 |

Of the primary's 215 gains over the local refit, 133 were recoveries and 82 were absent from the five-player inventory of frozen Direct, visit and exact 576-term students, and the earlier local and whole-board refits. This is novelty relative to those five, not historical novelty across all Zero. Of the 62 gains from the primary's prefix, **59 began with the same move as before**. On 820 roots the primary chose a winning first move, but 82 failed later. [Identity ledger](strategies.csv) · [Paired turnover](coexist.csv) · [Continuation](conversion.csv) · [Overlap](composition.csv)

There is a specific preservation argument for adding these rules to a fixed deterministic stateless policy. An available finish wins immediately. Without a finish, if exactly one opposing landing must be covered, every winning policy already covers it. When neither applies, the fallback is unchanged. Induction over remaining cells preserves all guaranteed wins. The third autonomous predicate also has a sufficient condition **when used as a filter**. [Proof, assumptions and limits](proof.md) · [Certificates](certificate.csv) · [Additional check](filter-certificate.csv)

The more general claim fails. The increasing-size refits lost 29, 67, 44 and 41 guarantees on successive steps even as totals rose. The last step recovered 45 old wins and added 42 first seen in this series. These are independently refitted prefixes of the training stream. We have no proof of indefinite lossless acquisition. [Sequence](sequence.csv)

## Can the architecture work without solver supervision?

The [autonomous students](transfer-plan.md) started with blank student tables and a frozen, previously self-taught Guided teacher. They received 512-simulation visit counts, never solver labels or a neural recommendation. The architecture and thresholds came from the research programme. This is a test of transferring the design into unprivileged fits, not a fresh autonomous discovery of the entire training pipeline.

1. On two 768-game histories, both students recovered the geometry. Their mean advantage over matched raw scorers was 7.62 points against ARENA. The visit masks still yielded **no** strict list. Even a 5% contradiction allowance on the pooled visits yielded no useful list. With 16,384 decisions per curriculum, mixing ordinary and broader positions added 2.15 points (0.19–4.11) over Guided-only starts on the eight-ply panel. [Coverage](coverage.md) · [Shifted games](eight.csv)
2. Separately provide all tied outcomes from generic one- to four-ply offline continuations over the students' experience. Unfinished continuations received zero. No search was used at inference. Both histories independently recovered the same programs. Horizon one learned to finish, horizons three and four learned the two predicates, horizon two learned a third. Raw observations yielded no such list. Across all eight fits the prespecified mean match effect was **−1.12 points** (−2.18 to −0.06). Returning the leftmost acceptable action at horizon two collapsed both students to 18.21%. [Horizon design](preservation.md) · [All outcomes](eight-horizon.csv)
3. The extra predicate describes an action that does not expose an immediate winning landing above the chosen cell. It is often satisfied by many moves. Keep the original score ordering within the allowed set. The resulting two students scored 37.99% and 37.60% on those eight-ply starts and went from 609 to 690 and 617 to 715 guarantees without losing any. The same program applied to championship Direct in the diagnostic interpreter improved public accuracy from 73.44% to 84.97%. [Execution comparison](filter-games.csv) · [Transfer](filter-panels.csv) · [Order](filter-order.csv)
4. In six further streams of uniform random play, four of six had recovered the same three predicates by 128 games. All six did so by 512 games and retained them at 1,024. The first stream at 1,024 was chosen in advance for the supplementary test. The other programs were never substituted based on score. [Emergence](emergence.csv) · [Protocol](renewal.md)

### Direct competition depends on where games begin

| Student | Original six-ply pairs | New eight- or ten-ply pairs | Fresh accuracy | Public accuracy | Guarantees |
|---|---:|---:|---:|---:|---:|
| Championship Direct | 20.36% | 27.44% | 75.41% | 73.44% | 553 |
| Same player plus autonomous filter | 26.71% | 36.38% | 81.51% | 84.97% | 688 |
| Autonomous pooled, filtered | 33.84% | 41.31% | 84.54% | 88.49% | 722 |
| Autonomous compact, plain | 32.71% | 40.97% | 83.98% | 88.14% | 713 |
| **Autonomous compact, filtered** | **33.94%** | **41.36%** | **84.16%** | **88.72%** | **726** |
| Privileged compact with rules | 41.89% | 48.49% | 88.47% | 90.41% | 759 |
| Privileged primary | 41.70% | 46.92% | 88.84% | 90.66% | 738 |
| Mirrored neural control | 38.53% | 40.53% | 83.39% | 78.96% | 600 |

The new 512 pairs split evenly between eight- and ten-ply starts. The prespecified compact filter effect was only +0.39 points (−0.06 to +0.84). The same student's retrospective six-ply effect was +1.22 (0.59–1.85). On those starts the compact autonomous player trailed the privileged compact player by 7.96 points (4.84–11.08), or 8.29 on 422 pairs free of later training transpositions. The pooled students saw 58,477 visit-labelled decisions before reflection. Neither the evidence nor supervision matches the privileged fits. The original six-ply score remains the better comparison for the direct challenge. [Shifted matches](renewal-games.csv) · [Position counts](renewal-exams.csv) · [Common six-ply comparison](bridge.csv)

## Does reorganisation improve execution?

The compact four-input student uses 264,523 bytes compared with 8,395,340 for the primary. Their difference against ARENA was only +0.20 points for the compact student (−3.10 to +3.49). This is a separately trained, much smaller model. Equivalence of these two players has not been demonstrated.

* Factoring common address expressions in an earlier 256-table six-input variant reduced static joins from 1,280 to 986. Exact packing reduced 4,197,694 bytes to 2,462,466 and preserved every leaf, but slowed the median decision from 34.94 to 53.80 µs. Eight-bit storage needed 1,053,466 bytes and changed 15 of 5,323 choices. [Storage](packing.csv) · [Execution](packing-test.csv)
* The new [execution schedule](schedule.md) instead observes each board once, shares original and reflected field accesses, and keeps the same order of floating-point additions. All 4,712,232 score bit patterns matched across eight players and 84,147 calls per player, including repeated timing boards. The compact player's medians fell from 38.91 to **17.21 µs**, and the primary's from 78.25 to **38.28 µs**. Raw controls gained too. Runtime indexing uses extra memory. The executable bytes on disk are unchanged. [Measured pairs](schedule-timing.csv) · [Summary](schedule.csv)
* The principal matched raw/relational fits had identical numbers of score slots, stages and action rows. Constructing and fitting the relational scorer took 49.56 CPU seconds versus 20.78 for the raw control, including the post-fit readout pass. Other fits and discovery cost additional time. The neural run used 24 passes and a different implementation. There was no strict wall-time or full training FLOP match. [Fit logs](training.csv) · [Neural training](control.csv)

## What kind of evidence would help the autonomous learner?

The last two studies isolate an ambiguity in the autonomous comparison. Changing from self-play to the privileged teacher changes both the boards and what the teacher tells us. Here we kept **all 35,691 boards identical**, together with the mixed four-input architecture, per-board weight, mirrors and two-rule prefix. The archived Guided search picked an inferior move 6,891 times. On 20,108 boards there were several equally good answers. These groups overlap.

| Supervision | Original score against ARENA | Repeat A | Repeat B |
|---|---:|---:|---:|
| Guided's top choice | 31.64% | 31.79% | 33.64% |
| Correct its errors, keep one answer | 36.62% | 37.65% | 36.43% |
| Allow every optimal answer | 41.89% | 40.33% | 39.21% |

When correction was necessary, we used the most visited optimal move. In the two new fits, averaged within each opening, correcting the recommendation added **4.32 points** (2.11–6.53). Allowing all the other equally good answers added **another 2.73** (0.42–5.05). Together these changes added 7.06 (4.57–9.54) and improved fresh accuracy by 5.48 points. Repeating the optimisation order test with different seeds addresses fit sensitivity. It reuses the same games and examination. All arms here are privileged, even the first, because the solver selected consequential boards. The number of pairwise training comparisons also varies.

The trade-off remains real. In the original fit the first and last rows both guaranteed 759 wins, but 38 identities were gained and 38 lost. In the new fits, expanding one correct answer to the full set changed totals from 760 to 748 and from 771 to 745, losing 42 and 59 individual guarantees. Better match play alone would have missed this.

[REPRESENT-029 design](labels.md) · [Counts](label-counts.csv) · [Including ungated controls](label-results.csv) · [Turnover](label-delta.csv) · [REPRESENT-030 design](label-repeat.md) · [Six refits](orders-results.csv) · [Per-fit changes](orders-delta.csv) · [Paired mean](orders-mean.csv)

## Conclusions for Zero III

1. **What limits transfer?** The earlier features made useful relationships expensive to express. Changing those features and learning short overrides resolved many immediate errors. Most remaining net match losses are concentrated in midgame choices beyond the reach of those rules. Our optimisation bounds leave room for other causes.
2. **Is there enough evidence?** Yes for a large improvement on these distributions. The frozen supervised player used the same examples as the local control. Whether Zero can acquire equally informative evidence entirely through its own investigations is open.
3. **Which player should we study next?** The preselected six-input player provides the primary evidence. For further experiments I would use the four-input mixed tables and the learned filter. They offer comparable observed strength at much lower storage and CPU cost. The leading models are too close to rank confidently.
4. **Did the learner find reusable computations?** Yes, within a supplied family of spatial hypotheses. The three inferred shapes were shared across 69 locations and independently rediscovered without labels. The conditional rules also emerged from short outcome experiments. We provided the operations to count, pool and compare.
5. **Can organisation also save work?** Yes for the shared field reads. They roughly halved execution time while preserving score bits. Aggressive packing reduced storage but cost time. Deep table recursion hurt transfer.
6. **Can knowledge coexist?** Under explicit conditions, yes. A sufficient filter preserves guarantees with fixed fallback play. Successive refits of that fallback still destroy capabilities.
7. **What about neural learning?** The mirrored neural comparator lagged on identical evidence, especially when a rule applied. Giving it the same learned prefix reversed the observed fresh ranking. This does not settle the relative potential of the two model families.
8. **What next?** Learn which alternatives to leave open. On independent self-play histories, compare one-winner imitation, partial preferences with abstention, and the same partial preferences with a budget for challenging the leading alternative. Keep the compact vocabulary fixed. Randomise allocation versus prioritising unresolved decisions at plies 12–25, matching total visits and reporting CPU. Leave untested pairs unlabelled. Track proof identities after each update. Freeze before a new paired six-ply examination. Keep ARENA and the solver outside all acquisition, selection and stopping decisions.

The most useful next result would be a repeatable gain over the autonomous 33.94% baseline without sacrificing verified capabilities. **ARENA Direct remains ahead.**
