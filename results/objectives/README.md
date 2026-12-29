# Zero III · Is the problem evidence, objective or optimisation?

**All three matter. The biggest obstacle to using the better objective was the evidence.** On the original 480 terms, fitting a rule that ranks acceptable moves above rejected ones reached **257 of 274** consequential decisions with exact labels. With Zero's own 64-simulation estimates the same fitting procedure reached **149**. Deeper search raised that to **179**. These are diagnostic fits on selected cases. The search-free championship tested separate, autonomous players.

![How the effect of the objective changes with evidence quality](evidence.svg)

[Predeclared design](protocol.md) · [Results by objective](diagnostic.csv) · [Search budgets](depth.csv) · [Championship](scores.csv) · [Retention](strategies.csv) · [Reproduction](../../scripts/objective-study.sh)

## DIRECT-017 · What counts as a mistake?

Use the [previous 309 conflicting pairs](../structure/README.md). The 618 occurrences contain 610 distinct boards, or 599 after reflection. Only 274 occurrences have two different possible game outcomes. Every legal move on the other 344 preserves the best result against perfect play.

The parent matched the search teacher on **209** occasions. Of those, 168 were optimal and 41 were suboptimal. Of the 409 disagreements, 286 were different but equally optimal decisions. The student rescued 32 teacher mistakes, surrendered 39 teacher successes and chose a different suboptimal move on the remaining 52. Exact imitation alone would score 493/618. The parent scored 486. [Per-model breakdown](accuracy.csv)

### Accounting for the 129-decision gap

We held the occurrences, vocabulary and tie rule fixed and changed one element at a time. These are in-sample counterfactuals. The diagnostic fits see only this selected sample. The original parent had a different training history.

| Step on the original vocabulary | Optimal / 618 | Change | Still below 615 |
|---|---:|---:|---:|
| Frozen parent | 486 | — | 129 |
| Production learner, search visit targets | 487 | +1 | 128 |
| Same learner, uniform over Zero's acceptable set | 487 | 0 | 128 |
| Same learner, uniform over exact optimal set | 529 | +42 | 86 |
| Same exact targets, cross-entropy near its numerical optimum | 565 | +36 | 50 |
| Ignore boards where all legal moves are acceptable | 592 | +27 | 23 |
| Rank every acceptable move above every rejected move | 601 | +9 | 14 |
| [Proven maximum for outcome-preserving decisions](../structure/bounds.csv) | 615 | +14 | 0 |

The last 14 are the distance between a regularised surrogate and the exact decision ceiling. There is no attribution to a single cause. The path matters. For example, optimising cross-entropy on Zero's estimated sets first gains only 9 (487 to 496). Replacing the evidence then gains 69 (496 to 565). The alternative order gains 42 and 36. These effects interact.

### DIRECT-018–022 · Controlled diagnostic

| Evidence and fitting rule | 480 terms | 576 · 301001 | 576 · 301002 | 576 · 301003 |
|---|---:|---:|---:|---:|
| Zero sets, current learner | 487 | 496 | 496 | 497 |
| Exact sets, current learner | 529 | 531 | 529 | 536 |
| Zero sets, optimised cross-entropy | 496 | 490 | 504 | 495 |
| Exact sets, optimised cross-entropy | 565 | 578 | 577 | 577 |
| Exact sets, ignore all-accepted boards | 592 | 603 | 601 | 601 |
| Exact outcomes, optimised centred regression | 554 | 562 | 561 | 565 |
| Zero sets, optimised ranking | 493 | 482 | 494 | 492 |
| Exact sets, optimised ranking | 601 | 614 | 616 | 616 |
| Exact decision ceiling | 615 | 617 | 618 | 618 |

Uniform cross-entropy encourages equal probabilities even where any move suffices. In an exploratory [ablation](mask.csv) we removed the contribution of fully accepted boards, keeping the denominator and regularisation fixed. This explains 27 of the 36 decisions gained by switching to ranking on the original vocabulary along the path above. With self-play estimates the same ablation produced **no improvement** on the original vocabulary. At 64 simulations Zero made a distinction on 320 of the 344 boards that have one perfect-play outcome. Different actions can still matter against fallible opponents.

The [production fit](../../examples/objective_diagnostic.rs) starts from the parent with added coefficients zero, shuffles identically and calls the existing Adam implementation for four two-pass rounds on all 618 occurrences, without mirrors. The table uses the raw fit. Averaging the exact-set fit equally with the parent reduced 529 to 501. As a tie-breaking sensitivity check, imitating only the leftmost exact optimum scored 459 with Adam and 554 with optimised cross-entropy. The choice of target matters even with perfect evidence.

The [numerical comparison](../../scripts/objective_diagnostic.py) uses L-BFGS on three convex losses. They are mean cross-entropy, mean half squared error on board-centred scores against four times the estimated value, and mean squared hinge loss with unit margin between accepted and rejected actions. Each board contributes the average over its relevant actions or pairs. All use a squared weight penalty with coefficient λ/2, λ = 0.00001. The 618-case numerical diagnostic starts from zero for each convex fit. We checked directional derivatives and used strong convexity to bound objective suboptimality by the squared gradient norm divided by 2λ, below 0.00001 in every run. This bounds loss only. Discrete decisions near a tie can still change. The exact ceiling comes from separate integer witnesses and contradictory rankings. No diagnostic weights are written or passed to the players.

### How much better evidence can search supply?

The original 512-simulation teacher chose optimally on 149/274 consequential cases. As a separate test, force **every** legal action and evaluate the resulting position from the opponent's perspective, then negate the most visited reply's mean reward. Use the exact game outcome on a terminal move. Accept any action within 0.10 of the highest estimate. The post-freeze [budget sweep](../../examples/objective_depth.rs) reproduces all the 64-simulation training estimates on these cases.

| Simulations per nonterminal reply | Best estimate optimal | Set includes an optimum | Set excludes every inferior move | Set exactly correct | Fitted ranking optimal |
|---|---:|---:|---:|---:|---:|
| 16 | 152 | 220 | 83 | 19 | 142 |
| 64 | 151 | 228 | 90 | 25 | 149 |
| 256 | 165 | 247 | 99 | 32 | 156 |
| 1,024 | 186 | 249 | 123 | 49 | 165 |
| 4,096 | 216 | 255 | 160 | 80 | 179 |

Every count is out of 274. At 64 simulations **46 sets excluded every optimal move** and **184 contained an inferior move**. Those categories overlap. At 4,096 the corresponding counts were 19 and 114. The fit uses all 618 positions and the original vocabulary. Even when the best estimate improves, only some of the benefit reaches the fitted policy. Forcing each action costs more than one root search at the same nominal budget.

## Autonomous training

We reused three independent 1,024-game streams with a shared parent. The [training evidence](../../examples/action_values.rs) covers 74,108 decision occurrences and 393,511 legal actions before reflection. The 128 additional games per stream stay outside fitting. All seven methods receive the same positions and are charged the same precomputed evidence for comparison. Visit imitation would not require the extra searches in ordinary use. No handcrafted tactics, external neural moves or solver labels enter training.

We kept the 480 original terms and each stream's fixed 576-term template list. Added slots start at zero. The [learner](../../examples/objective_fit.rs) updates the fast weights through four successive quarters of 256 games, with two passes per quarter including reflected lessons. Batch size is 128. Adam restarts each quarter at 0.009, halved on pass two. Each published snapshot averages the fast weights and original entry weights equally. The fast weights continue into the next quarter. The extra templates were previously discovered from the entire stream. This tests successive weight updates with known structure.

| Method | Training signal |
|---|---|
| Visits | Cross-entropy against 511 child visits. All weight updates checked against the production learner at each revision |
| Preferences | Logistic loss on ordered actions separated by more than 0.10, weighted by the estimated gap |
| Acceptable mass | Negative log probability assigned to the entire acceptable set. No gradient when all moves qualify |
| Value | Regress centred move scores on four times the centred action estimates |
| Separate | Mass training plus 16 repeats per pass of available historical conflict pairs, using their mean loss |
| Joint | Same pair exposure with a smooth maximum of the two losses, emphasising the harder decision |
| AdaGrad | Mass objective with accumulated squared gradients and a starting rate of 0.09 |

Extra rehearsal starts once both pair members have arrived. Pair identities came from the full historical self-play conflict inventory. The joint comparison holds replay cost fixed against separate rehearsal. AdaGrad changes both update rule and base rate. The convex diagnostic ranking uses a squared hinge on set membership. The competitive preference arm uses logistic loss on value gaps. They are distinct experiments.

## DIRECT-023 · Retention and acquisition

We rechecked all legal defences on the previous two strategy panels at each recorded checkpoint. The stricter second panel excludes training roots and logged continuations including reflections. It contains 1,376 roots and 534 entry guarantees. These cohorts have been examined before. They are separate from training and do not constitute a newly sealed population.

| 576-term player | After 256 games | 512 | 768 | 1,024 | Retained at end | Gained / lost vs entry | Survived every revision |
|---|---:|---:|---:|---:|---:|---:|---:|
| Visits 301001 | 541 | 534 | 528 | 540 | 506 | 34 / 28 | 472 |
| Mass 301001 | 497 | 496 | 496 | 493 | 442 | 51 / 92 | 402 |
| Visits 301002 | 521 | 529 | 527 | 530 | 492 | 38 / 42 | 466 |
| Mass 301002 | 502 | 476 | 477 | 490 | 439 | 51 / 95 | 383 |
| Visits 301003 | 527 | 522 | 542 | 535 | 491 | 44 / 43 | 470 |
| Mass 301003 | 474 | 516 | 485 | 477 | 430 | 47 / 104 | 385 |

The primary mass student gained 34 guarantees in the last revision alone. Of those, 23 were recoveries from an earlier snapshot and 11 appeared for the first time in that sequence. First appearance does not imply novelty across the wider historical archive. On the original 3,122-root cohort the structural mass players finished with 1,483–1,506 guarantees versus 1,590–1,600 for visits (entry 1,556). [All transitions](strategies.csv) · [Per-position verdicts in manifest order](proofs.txt)

## DIRECT-024 · Independent championship

The 43 Zero entrants and the fixed ARENA Education neural policy played without search. Each Zero player faced ARENA on the same 512 newly reserved six-ply openings in both colours, scored one for a win and half for a draw. The independent grid referee checked **44,032 games** and consistent ARENA moves on 88,097 distinct prefixes. The parent scored **21.39%** here. Earlier championships used different starts.

| Structural vocabulary | Visits | Acceptable mass | Paired difference in points, 95% interval |
|---|---:|---:|---:|
| 301001 · primary | 23.97% | 24.46% | +0.49 [−1.37, +2.35] |
| 301002 | 22.95% | 24.22% | +1.27 [−0.61, +3.15] |
| 301003 | 23.24% | 24.37% | +1.12 [−0.86, +3.11] |

The primary player won 212, drew 77 and lost 735. Its public solver accuracy was 4,845/6,705 (72.26%). All three paired intervals include zero. The independent unit is an opening, averaging the two colours. The following means describe the three streams on shared openings.

| Method | 480 vs ARENA | 576 vs ARENA | 576 public accuracy | 576 mean strategy guarantees / 534 entry |
|---|---:|---:|---:|---:|
| Visits | 22.97% | 23.39% | 73.78% | 535.0 |
| Preferences | 23.68% | 22.72% | 71.80% | 489.7 |
| Acceptable mass | 23.29% | 24.35% | 73.88% | 486.7 |
| Value | 23.89% | 24.41% | 73.42% | 503.0 |
| Separate | 22.43% | 22.71% | 73.14% | 424.3 |
| Joint | 22.31% | 22.27% | 72.82% | 408.0 |
| AdaGrad | 23.29% | 24.12% | 73.04% | 484.0 |

The highest observed individual score was 24.76% and the highest public accuracy 75.23%, on different students. Neither target was reached. Neither joint replay nor the alternative optimiser showed a clear advantage over its matched control. [Scores and paired intervals](scores.csv) · [Full transcripts](matches.txt) · [Public and diagnostic decisions](decisions.txt)

## What to test next

Hold the vocabulary and total search budget fixed. Compare uniform forced replies with extra search allocated where independent continuation estimates disagree about which actions to reject. Protect existing strategies on a separate self-play cohort. Require improvement in independent play and retention before replacing any reference.

## Reproduction

[Protocol](protocol.md) committed at `e25a310`. [Players](students.sha256) frozen at `1b44223` before this external examination. The depth and masking analyses are exploratory follow-ups. Use a clean checkout with the [prior dependencies and assessment assets](../zero-iii/methods.md). Numerical losses and last digits can vary with SciPy and hardware.

```sh
shasum -a 256 -c results/objectives/freeze.sha256
scripts/objective-study.sh
```

The runner regenerates self-play inputs if missing, checks their hashes and the hashes of all action estimates and player files, then runs external assessment. In raw matches ARENA is listed first. In all summary tables scores are Zero's. Panel predictions list the 6,705 public cases followed by the 618 conflict occurrences. A checkpoint filename gives method, vocabulary width, history seed and quarter. The 256 confirmation openings remain unused.
