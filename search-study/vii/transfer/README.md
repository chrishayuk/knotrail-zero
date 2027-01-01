# Zero VII · What does a later discovery depend on?

[Open the executable notebook](Inheritance.ipynb) · [Protocol](plan.md) · [Reproduce](reproduce.md) · [Previous experiment](../README.md)

**The effect of an inherited computation depends on when it is available.** Fitting around inherited weights and then deleting them was costly. Withdrawing them during learning avoided most of that damage. We have no clear evidence that a gradual withdrawal schedule or a learned choice of parents improved play over the simpler controls.

## One case where a new link matters

In Othello history 9, donor node 1370 had an earlier mathematical witness of expressivity. Its imported activation, node 4218, had a direct scoring weight of zero. The learned ranking assigned it to condition pair (15, 39), which had missed the first block's eight slots. In block two the learner selected the conditioned pair as node 1228 with coefficient 17,668 millionths. Its parent now controls when that child contributes. The supplied language includes pair counts, nonzero tests, conditional execution and additive scores.

On **root 296** of panel r, all four legal moves win with perfect continuation. All five variants choose G2. When White replies F8, only the intact policy chooses D2. The scores below are raw millionths, with larger preferred.

| How the child was fitted and used | D2 | A4 | Result against the worst defence from the root |
|---|---:|---:|---|
| Conditioned throughout | 178,909 | 170,677 | Win |
| Trained with the condition, then made unconditional | 178,909 | 188,345 | Loss |
| Same fit, child muted | 90,569 | 170,677 | Loss |
| Refit with this assignment withheld | 133,265 | 185,690 | Loss |
| Same refit, condition attached afterwards | 133,265 | 174,808 | Loss |

An unconditional child adds 17,668 to A4. The learned condition prevents that contribution while allowing five units at D2. In the refit, the same pair received two smaller coefficients, 8,374 and 2,508. Adding the condition afterwards was insufficient. This is a particular learned dependency, with no proof that every possible alternative fit would fail.

The notebook independently enumerates all opponent replies from recorded native action scores. The seven terminal paths for the intact policy all win. One losing line under each intervention is G2 F8 A4 D2 B7 B8, ending 29–35. An independent replay checker initially mishandled terminal perspective after a pass. It now counts from the fixed player's side, replays every line and checks all outcomes against Rust. No training or competition used that checker.

**There is a trade-off.** Across all 512 six-empty roots the intact player had 182 guaranteed wins. Relative to the paired refit it gained roots 68, 233, 296 and 299 and lost 139, 333 and 508. Against the same fit with its condition released, the intact player gained two and lost four. Muting this child lost 296 and gained none. Those are three different interventions. At root 22 in history 0, releasing another link costs a win, yet a refit without that assignment still wins. A dependency within a fitted policy does not establish necessity during learning.

These examples were found retrospectively. [Individual refits](results/cuts) cover all four strategy and parent combinations with an accepted certified child. They use the same evidence, slots, starts and opponent seeds. Their repeated controls add no independent histories.

## Temporary support during learning

[Withdrawal data](results/w/summary.json). Four blocks on each of 36 earlier teaching histories. Each digit gives the inherited coefficient multiplier in thirds before fitting that block. All variants had the same inherited priorities. The first two constant and all four zero blocks matched the archived decisions, offers, score digests and losses. The two middle schedules received equal total exposure.

| Weights during fitting | Off during play | On during play |
|---|---:|---:|
| Never 0000 | 51.14% | 47.74% |
| Constant 3333 | 41.88% | 50.73% |
| Gradual withdrawal 3210 | 52.33% | 50.00% |
| Abrupt withdrawal 3300 | 51.99% | 50.50% |

* The primary contrast, gradual versus never with both off at play, was **+1.19 pp** with paired 95% interval **[−0.86, +3.24]**, ahead in 20/36 histories. Gradual versus abrupt was +0.35 [−1.40, +2.09]. The gradual advantage over never was +1.91 in the 1,024-simulation teaching cohort and +0.48 in the 512 cohort. Both intervals contain zero.
* Keeping old weights at play helped by +8.84 [5.33, 12.36] after constant exposure, and hurt by −3.40 [−6.07, −0.72] after zero exposure. The interaction was **+12.24 [8.92, 15.56]**, positive in 33/36. The earlier two-block observation was +13.06. These share teaching histories and use different fresh openings.
* With weights off at play, constant exposure was −9.26 [−12.98, −5.53] relative to never. Giving the learner time to adapt matters here. We did not isolate a special benefit of the taper shape.
* Of 512 separate six-empty roots, the gradual player chose an optimal move on 458.64 on average and guaranteed 178.56 wins. It lost 12.81 entry wins and added 29.69. Never scored 458.17 optimal and 178.97 guaranteed, losing 13.64 and adding 30.94. Neither preserves all established skills.

## Can a learner allocate parent opportunities well?

[Parent data](results/r/summary.json) · [Lineage](results/r/lineage.gz). Twelve archived target histories, four blocks apiece. At each step the native graph screens 64 proposals, offers eight jointly and privately tests three step sizes against held-out imitation loss. Acceptance applies to the whole block. After the common first block, each promotion arm reopens the same 16 previously unselected coordinates per history, within the same 64 seats. The flat control reopens them without conditions. Ordinary growth spends those seats on ordinary proposals. The remaining 48 coordinates per block are matched between reopening arms. Repetition can fit a coordinate more than once.

| Selection rule | Accepted conditional updates | Intact | Release after fitting | Attach to flat fit |
|---|---:|---:|---:|---:|
| Ordinary growth | 0 | 50.78% | — | — |
| Flat reopening | 0 | 52.34% | — | — |
| Random | 43 | 52.28% | 50.72% | 51.27% |
| Source pair frequency | 53 | 51.73% | 48.86% | 50.85% |
| Immediate merit | 48 | 51.24% | 47.10% | 52.90% |
| Activation diversity | 42 | 50.46% | 49.22% | 51.04% |
| Predicted future merit | 53 | 52.73% | 48.54% | 52.12% |
| Measured child merit | 44 | 49.54% | 51.63% | 51.92% |
| Temporary rotation | 58 | 53.52% | 48.73% | 51.20% |
| First-block discoveries | 58 | 51.92% | 46.26% | 52.25% |

The primary exploratory contrast, predicted merit versus flat, was **+0.39 pp [−2.43, +3.21]**, six histories ahead and one tied. Against random it was +0.46 [−2.80, +3.72]. Releasing its conditions after fitting cost 4.20 [0.66, 7.74]. The model depends on its acquired links, yet the flat learner remains competitive. Measured child merit versus flat was −2.80 [−6.57, +0.97]. Temporary rotation had the largest observed score, +1.17 [−0.96, +3.30] versus flat. The rotation used random halves A, B, A. No winner is established.

The supplied ridge predictor used the opposite six practice sources, predicting a second child probe from parent descriptors and a different child on 256 discovery rows. All arms shared screening work. Practice used retained UCT 384 data and target fitting used UCT 768 data. The proxy measured change in regularised gradient merit versus a flat child. It never saw match outcomes. In an exploratory check on the unused second target probe, the selected half had a mean merit difference 0.00607 above the remaining half [0.00039, 0.01175]. This is a different child on shared observations. The estimate is descriptive given multiple comparisons and shared practice fits. It does not demonstrate prediction of competitive value.

Across the seven source rankings the 14 previously certified parents received 128 of 4,032 conditional slots. Three produced five accepted updates across four distinct combinations. The other 3,904 slots yielded 336 updates. These repeated opportunities are correlated. The certificates concern expressibility and were hidden from the ranker. First-block parents are a separate exploratory strategy. Their successful use establishes bounded reopening and reuse. The experiment does not learn when to initiate reopening or make recursive promotion self-sustaining.

## Scope and costs

Each score averages 64 fresh paired starts per fit, both colours, draws half, UCT 100 opponents with common random seeds and no inference search by Zero. Openings alternate 16 and 24 placements and exclude earlier teaching and tested roots up to symmetry. The two panels have distinct starts. The main studies cover 36,864 and 39,936 game records including interventions. Shared paths were evaluated once where possible. The 512 six-empty roots per study are shared across fits. Perfect values entered assessment only. A guaranteed win fixes the player's continuation against all legal replies. Intervals use paired Student differences over history and opening panels, conditional on three shared bases. Secondary comparisons are unadjusted. No newly trained source histories, other games, championships or lifetime learning claims are involved.

Native fitting took 87.15 and 191.51 CPU seconds, plus 1.88 practice and 1.89 target screening seconds. The main examiners used 209.17 and 125.83 CPU seconds for play and 9.72 combined for endgame proofs. Compiled scores matched 3,128,868 and 2,569,690 final native graph scores on discovery and private rows. The individual refits cost another 6.13 native fitting and 6.89 play CPU seconds. These components exclude original acquisition, orchestration, independent auditing and guard pauses. One low-priority worker ran at a time. The assessment resumed at the study boundary. All experiments stayed local.

**Next experiment.** Compare parent–child pairs by their incremental behavioural benefit against an actual displaced proposal on independent practice histories. Include a refit without that link. Test the selected rule on new source histories. Keep a separate criterion for execution dependencies. A dependence score alone can reward a brittle fit.
