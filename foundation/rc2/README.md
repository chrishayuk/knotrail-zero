# Can Zero beat ARENA with the search switched off?

**Leave the video ending unchanged.** Connect Four Direct scored 35.27% and 38.28% against native ARENA Direct. Othello produced a separate positive result. A simple rule concentrating search on late disagreements beat the existing Guided player twice under equal CPU credit. The attempted RC2 Direct extension failed qualification. Retain the six Foundation 1 references and the existing RC1 pin.

[Challenge Board 33](OneMove.html) · [Destination notebook](Destination.ipynb) · [Protocol](PLAN.md) · [Registered follow-ups](FOLLOWUP.md) · [Reproduction](RUN.md)

## Connect Four without simulations

Six histories used 16,384 discovery roots in each of three bands, 294,912 roots overall, with nested smaller fits. Teaching compared every legal move by terminal play against Foundation 1 Direct. The private examination used 64 colour-reversed openings per fit against both incumbent and historical Direct. Three histories chose the 4,096-root additive policy. One limited its expanded player to 8–19 stones. Two retained the original. All choices were frozen before external play. The native ARENA binary and weights matched the Championship III hashes. Both players had zero inference simulations. Zero evaluates candidate moves and can invoke earlier scorers. Calling that one evaluation would be misleading.

| Direct vs ARENA | [First 256 pairs](results/c-arena0.json) | [Another 256 pairs](results/c-arena1.json) |
|---|---:|---:|
| Foundation 1 | 36.13% | 39.84% |
| **Private selection** | **35.27% [32.16, 38.38]** | **38.28% [35.20, 41.37]** |
| Predesignated build 0 | 34.86% | 38.96% |
| Learned phase permissions | 35.64% | 38.95% |
| Additive 256 | 31.58% | 32.52% |
| Additive 1,024 | 34.33% | 36.69% |
| Additive 4,096 | 34.85% | 37.87% |
| Additive 16,384 | 34.65% | 38.23% |
| Expanded 256 / 1,024 / 4,096 | 27.34 / 32.39 / 32.83% | 28.66 / 32.39 / 32.67% |
| Progressive backward | 34.26% | 36.87% |
| Refit under repeated deployment | 34.28% | 36.33% |
| Acquired continuation value | 15.06% | 14.26% |
| Ordinary value | 14.83% | 14.62% |

The private selections gained 63 wins and lost 97 on the first panel, then gained 58 and lost 90. These counts include all six fits playing shared starts. Paired differences versus the incumbent were −0.86 [−2.07, +0.35] and −1.56 [−2.74, −0.39] points over openings. Intervals across fit means were [−1.69, −0.03] and [−3.35, +0.23]. Head-to-head scores against Foundation 1 were 49.59% and 48.32%. The solver accuracy and competitive gates failed, so no new Connect Four Guided clock comparison was authorised by the protocol.

The original 28 features include two prior policy votes. Expansion fits six residual-selected products. Backward fitting uses later acquired bands as label producers. Repeated fitting uses one pass under the previously fitted 1,024-root player. The value models predict absolute outcomes using 26 features without policy votes. The severe weakness of that arm is confounded with the feature change. The scope learner chooses among all subsets of the three expanded bands. Separate fits use the same starting roots. The study tests this bounded recipe.

### How much was available?

The Pascal Pons solver was used only for assessment. On the fresh sample a mistake means forgoing the best available outcome class, including a draw. A missed win means that an optimal winning action existed and the incumbent missed it. The last column counts all optimal legal alternatives across the mistaken roots.

| Stones | Fresh roots | Mistakes | Missed wins | Optimal alternatives |
|---|---:|---:|---:|---:|
| 0–7 | 99 | 12 | 10 | 16 |
| 8–13 | 96 | 3 | 2 | 6 |
| 14–19 | 96 | 4 | 4 | 10 |
| 20–25 | 96 | 3 | 2 | 5 |
| 26–31 | 96 | 0 | 0 | 0 |
| 32–41 | 96 | 0 | 0 | 0 |

The opening group includes the unique empty board. These random legal positions contain many easy wins. Zero observed late mistakes does not imply perfect late play.

On the [6,705 historical decisive cases](results/c-qualification.json), the incumbent reproduced 5,973 optimal decisions (89.08%). Its 732 mistakes included 339 outside 8–25 stones. A player fixed elsewhere can reach at most **6,366 / 6,705 = 94.94%**, four correct answers short of the 95% target. This is an exact bound on this panel and these permissions. The union of all tested decisions across histories repaired 302 of 393 in-scope errors in hindsight, giving a tighter 93.59% ceiling for this bank. Selected accuracy was 89.04%. Removing all 112 historical cases matching a training or private root up to reflection gave 89.14% incumbent and 89.09% selected.

At the first [actual divergence](results/opportunity.json) against ARENA, the chosen change improved the perfect-play outcome 69 times and worsened it 71 times on panel one. The counts were 50 and 76 on panel two. Even among WDL-equivalent changes, 47 improved actual outcomes and 63 damaged them, followed by 49 and 82. The 819 distinct queried positions support multiple fit-specific comparisons.

### One real acquired strategy

On 96 positions at 20–25 stones, we followed the current policy at every own turn and examined every opponent reply until a refutation or proof. Foundation 1 guaranteed 66 wins. Two selected fits added one win and four retained exactly 66. The 16,384 additive arm added one in five fits. All these gains refer to the **same position**, index 33. No baseline guarantee was lost by those two procedures here.

Play [the example](OneMove.html). At 23 stones both the incumbent and selected fit 5 choose column 5. After Red plays 7, the incumbent chooses 4 and the challenger chooses 7. [Both moves permit a perfect-play victory](results/example.json). Red can defeat the incumbent. The challenger returns control to the original player after its 25-stone choice and wins against every reply from the original root. A fixed strategy can gain a victory without improving its first decision or even the solver class of the decision that changed.

## Othello Direct at 17–20 empty squares

We kept all earlier and later computations fixed, with 512 balanced training positions per fit. Trials play against A, the Foundation 1 Direct VALUE fit 1. One change releases authority on the first actual difference. Repeated deployment applies the policy throughout the window. Refit backs up one iteration under the acquired continuation. Joint selection uses private games against two Zero opponents to choose among 25 combinations of policies at 19–20 and 17–18, including the unchanged alternative. This jointly selects existing layers without jointly refitting their weights.

| Score vs A | [Panel 1](results/o-results0.json) | [Panel 2](results/o-results1.json) |
|---|---:|---:|
| **Frozen RC1** | **55.52%** | **57.21%** |
| Single change | 54.95% | 56.90% |
| Repeated changes | 54.83% | 56.61% |
| Acquired continuation, once | 54.98% | 56.32% |
| Acquired continuation, repeated | 54.72% | 56.58% |
| Joint selection | 55.39% | 56.87% |
| Ordinary position value | 51.25% | 52.90% |
| RC1-specific destination value | 50.57% | 53.29% |

The specific model trailed RC1 by 4.95 [2.57, 7.32] and 3.92 [1.28, 6.57] points, with 380 wins gained and 544 lost, then 422 gained and 551 lost. Its differences from ordinary value were −0.68 and +0.39 points. Substituting A as finisher produced inconsistent interactions (+0.50 and −0.50 points). Against [the other Zero opponent](results/o-results2.json), joint scored 55.19%, RC1 54.64%, and destination 49.27%.

### Predicting the board and choosing a move

The matched value estimators see the same 19 afterstate counts. Their supervision differs only in who finishes our games. The students predict terminal points after each possible move, then choose by raw predicted value. They never simulate a destination at deployment. The ordinary control uses Foundation 1 as a proxy for ordinary position value. Neither model estimates optimal play.

On 768 held-out positions, the RC1-specific predictor lowered mean squared error against RC1 outcomes from 0.18989 to 0.18370. Nearly all the improvement was in estimating average outcomes across legal moves. We registered a second examination before generating another 768 positions.

| RC1-specific minus ordinary prediction | [First check](results/partition.json) | [Fresh roots](results/replicated.json) |
|---|---:|---:|
| Total squared error | −0.00619 | −0.00824 |
| Squared average error on each board | −0.00614 | −0.00760 |
| Residual variation among moves | −0.00006 | −0.00064 |
| Selected action score difference | +0.72 pp | +0.91 pp |

On the fresh roots about 92% of the improvement came from the board average. Across six histories the interval for the remaining error difference was [−0.00161, +0.00033]. The action score interval was [−0.08, +1.90] points. The small residual effect remains uncertain. The [notebook](Destination.ipynb) shows how shifting all scores together changes prediction error while preserving every preference. For QLM the equivalent diagnostic would separate predicting overall context difficulty from ranking alternative continuations. No language transfer is established.

## Othello Guided

**The competitive improvement was in allocating search time.** The rule is supplied. RC1 Direct plays until at most 16 empties remain, then compares its proposed move with Foundation 1 Direct A. It commissions Guided search with RC1 as the root prior only on disagreements. Every other non-pass decision uses RC1 directly. This is a search-assisted player. The lab clock grants both sides 800 µs per placement. The selective player carries unused credit forward and can spend up to 5 ms on one investigation. Foundation 1 Guided spreads its budget over all placements. The comparison tests both the scheduling and player differences.

| Against Foundation 1 Guided | [First 256 pairs](results/credit.json) | [Fresh 512 pairs](results/rep-credit.json) |
|---|---:|---:|
| Foundation 1 Guided mirror | 52.25% | 49.66% |
| RC1 prior on every root | 50.20% | 50.63% |
| RC1 with random late investigations | 49.41% | 54.98% |
| **RC1 investigating disagreements** | **56.35% [52.26, 60.44]** | **59.91% [57.07, 62.76]** |
| Paired difference from random | +6.93 [2.65, 11.21] pp | +4.93 [1.89, 7.98] pp |
| Actual selective CPU per placement | 647.47 µs | 647.51 µs |
| Actual opponent CPU per placement | 800.07 µs | 800.09 µs |

The selective player scored 277 wins, 23 draws and 212 losses, then 600 wins, 27 draws and 397 losses. It searched on 1,830 of 12,357 placements and 3,628 of 24,715. The random player investigated 1,849 and 3,837 times at 662.95 and 682.35 µs per placement. It used a fixed 45% trigger rate in the same late window. This approximates frequency, with neither exact action nor spend matching. Selective play gained 77 wins and sacrificed 47 versus random in the first examination, then gained 158 and sacrificed 111. The paired advantage over the timed mirror was +4.10 [−0.53, 8.73] and +10.25 [6.78, 13.72] points. A mirror can differ from 50% because independently timed identical searches can finish different simulation counts.

Total budget is an entitlement, with small overruns on completed simulations. The largest selective final-game overrun was 18 µs on replication. Pilot and follow-up measured native decision CPU. Python dispatch and game handling are excluded. This is a repeated comparison on the pinned RC1 build 0 with new opening samples. Other fits, clocks, opponent types and hardware are untested for this particular schedule.

### Why test the schedule?

The preceding pilot allowed up to 2 or 5 ms each turn without banking. Each clock used 64 new paired openings per arm against Guided. The two clock populations differ.

| Choice | [2 ms](results/g-2000.json) | [5 ms](results/g-5000.json) |
|---|---:|---:|
| RC1 root prior | 47.66% | 53.52% |
| RC1 root prior only late | 50.00% | 53.13% |
| RC1 internal tree priors late | 38.28% | 42.97% |
| RC1 rollout policy late | 26.95% | 23.83% |
| Selective investigation | 43.75% | 49.22% |
| RC1 Direct alone | 30.08% | 32.42% |

At 5 ms the all-root arm averaged 3,548 simulations per placement, inner priors 2,481 and late rollout substitution 1,437. Selective used only 787 µs on average despite the larger entitlement. This motivated the separate 800 µs banking study. The branch does not demonstrate a win under a strict identical per-turn cap.

## Interpretation and verification

Scoring is 1, ½, 0. Both seats are paired before uncertainty calculations. Tables give two-sided 95% t intervals over independent sampled openings, averaging fits first where applicable. Intervals over six training histories are separate. They do not combine both sources of variability. Comparisons share starts, and exploratory arms are unadjusted for multiplicity.

[Timing records](results/acquisition.json) cover 421.73 process CPU seconds for Connect Four fixed labels and 82.17 for fits including feedback and private play. The largest recorded fit process used 1.16 GB peak RSS. Othello initial labels including diagnostic checks used 28.53 seconds and fitting used 25.41. These charges omit prior history, separate child processes, assessment, and some orchestration. They cannot establish lifetime savings.

[Independent Connect Four checks](results/c-audit.json) cover 1,974,753 teaching paths, 370,212 feedback paths, 29,184 private games, 141,312 qualification paths including controls and 3,264 all-reply streams. [Independent Othello checks](results/o-audit.json) include 138,240 direct assessment paths and 1,536 pilot games. The two credit audits check all 6,144 further complete games. These totals include duplicated controls and related trajectories. The [native selective replay](results/verified-clock.json) checks decisions by recorded simulation count, with the original seeds, rather than repeating elapsed time. All evidence is internal.

For Connect Four, measure the opportunity to generate missing alternatives earlier, including the 229 historical opening mistakes. For Othello, test the unchanged credit policy with fresh RC1 training histories, equal bursts for both sides and a late schedule independent of disagreement. Keep the Direct learning question separate. Optimise action differences conditional on a board before asking the learner to steer play.
