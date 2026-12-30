# Zero XIII · Should Zero change its mind?

**On one Connect Four computation, a learned judge improved both competitive score and the net number of guaranteed wins against a frozen incumbent. It still lost 12 existing guarantees.** The result held on a larger, separately registered confirmation sample. Othello did not replicate the ranking result. Ten successive Othello proposals still produced regressions.

[Open the offline explorer](Judgement.html) · [Run the notebook](Judgement.ipynb) · [Reproduce the research](REPRODUCE.md) · [Original protocol](protocol.md) · [Confirmation protocol](confirmation.md)

## What changed

The incumbent picks A. One extra scoring term can propose B. If the two agree, there is nothing to decide. Otherwise Zero estimates the difference in outcomes from switching to B. The executable judge accepts a positive estimate and stays with A otherwise. A stricter variant abstains on conflicting evidence and also stays with A. Neither searches at inference.

The two fixtures are the Zero XI Othello H11 lesson-eight increment (7,24) and the historical Connect Four seed 101 step 100 player with term 176 off versus on. These are deliberately chosen research cases. In particular, the Connect Four opponent here is the term-off player. Neither championship was rerun.

Each game contributed three archived autonomous streams of 768 disagreements. The targets came from paired game continuations. We supplied the probe locations, score decompositions, tree learner, ranking and acceptance rules. Zero learned the splits and outcome estimates. Exact answers were confined to assessment. No learned tactical concept or new primitive is claimed.

## The confirmation test

Two initial samples prompted a [separate registration](confirmation.md) before drawing any new examples. The judge and its zero threshold stayed frozen. On **16,384 ordinary six-empty Connect Four positions**, 7,330 were guaranteed wins for the incumbent. A guarantee requires the fixed player to win against every legal reply. Head-to-head scores use **8,192 additional paired starts**, each played both ways against that incumbent, with a draw worth half.

| Policy | Guarantees gained | Lost | Net | Score and paired 95% interval |
|---|---:|---:|---:|---:|
| Incumbent | 0 | 0 | 0 | 50.00% |
| Always accept | 315 | 660 | −345 | 50.15% [49.64, 50.66] |
| Quarter weight | 68 | 159 | −91 | 50.81% [50.46, 51.16] |
| Half weight | 157 | 311 | −154 | 51.41% [50.99, 51.84] |
| Unanimous approval | 0 | 0 | 0 | 50.53% [50.28, 50.79] |
| **Positive mean** | **36** | **12** | **+24** | **51.08% [50.70, 51.46]** |

The positive-mean judge retained 7,318/7,330 (99.84%). The net change across all roots was +0.146 percentage points [0.064, 0.229]. Both lower bounds passed the confirmation criteria. Twelve losses satisfy the observed 0.5% budget and fail strict preservation. This budget is an empirical count, with no population risk guarantee.

Half weight was competitive. The judge minus half was −0.34 pp [−0.84, +0.17] for score and +1.09 pp [+0.83, +1.35] for net guaranteed wins. There is no established competitive advantage over half weight. Of the full term's 315 new guarantees, the judge kept 35, forfeited 280 and added one different win. It prevented 649 of the full term's 660 losses and introduced one different loss. The identities matter.

## Recognition, intervention and consequence · JUDGE-001–003

Ordinary roots have two or more legal moves. Activation means a changed score for at least one candidate. The next columns count changes of the selected move and improvements or deteriorations of its exact value with optimal subsequent play. A different first move often makes no difference to that value.

| Ordinary sample | Roots | Active | Changed | Better / worse with full term | Changed by judge | Better / worse with judge |
|---|---:|---:|---:|---:|---:|---:|
| Othello A | 4,096 | 2,078 | 56 | 5 / 1 | 55 | 5 / 1 |
| Othello B | 4,096 | 1,984 | 52 | 7 / 1 | 48 | 6 / 1 |
| Connect Four A | 4,096 | 2,284 | 547 | 81 / 146 | 32 | 12 / 3 |
| Connect Four B | 4,096 | 2,340 | 531 | 72 / 147 | 28 | 11 / 4 |
| Connect Four confirmation | 16,384 | 9,405 | 2,166 | 323 / 618 | 149 | 38 / 17 |

**How much information does the ranking carry?** A separate challenge sample deliberately selects six-empty disagreements. Rank proposals by the frozen estimate, accept exactly half, and compare with uniformly accepting the same number. Units below are additional game points per 100 disagreements, including unchanged outcomes. Intervals resample roots and redo the ranking. The last three columns give total point changes relative to always keeping A. Hindsight is the best possible selection at that count using exact answers.

| Panel | Benefits kept | Harms prevented | Judge over random, 95% interval | Judge | Random | Hindsight |
|---|---:|---:|---:|---:|---:|---:|
| Othello A | 44/74 | 8/11 | +1.71 [0.34, 3.42] | +37 | +28.25 | +65 |
| Othello B | 39/69 | 13/25 | +0.78 [−0.88, 2.34] | +23.5 | +19.5 | +59.5 |
| Connect Four A | 60/83 | 101/155 | +6.79 [4.44, 9.28] | +3 | −31.75 | +62.5 |
| Connect Four B | 38/64 | 110/168 | +5.76 [3.27, 8.40] | −18.5 | −48 | +47 |
| Connect Four confirmation | 208/285 | 400/581 | +7.60 [6.64, 8.91] | +17.5 | −138.25 | +214 |

A and B have 512 cases each. Confirmation has 2,048. **Connect Four B illustrates the risk of a quota.** Ranking beat random but cost 18.5 points against keeping A. The executable positive-mean judge accepted just 36 proposals there and gained 5.5 points. The slider exposes the entire hindsight frontier. It does not tune the policy.

## How much should be accepted? · JUDGE-004–008

On the 2,048 fresh disagreements the executable judge accepted 126. It kept **40/285 benefits (14.04%)**, avoided **570/581 harms (98.11%)**, sacrificed 245 benefits and allowed 11 harms. The other 75 accepted changes preserved first-move value. Net change was +24 points versus −17.01 expected for uniform choice of 126, with +126 possible in hindsight. This +24 and the +24 complete guarantees above happen to coincide on separate samples with different units.

| Positive-mean judge | Accepted / 512 | Benefits kept | Harms prevented | Unanimous variant accepted / abstained |
|---|---:|---:|---:|---:|
| Othello A | 486 | 72/74 | 0/11 | 245 / 265 |
| Othello B | 476 | 66/69 | 1/25 | 233 / 275 |
| Connect Four A | 34 | 10/83 | 149/155 | 1 / 69 |
| Connect Four B | 36 | 10/64 | 166/168 | 0 / 57 |

On ordinary Othello A and B the full term gained 8 and 16 guarantees and lost 1 and 2. The judge gained 8 and 15 and lost those same 1 and 2. Scores against off were 54.32% and 54.30% for the judge, versus 54.52% and 56.25% for full. There is little evidence of effective harm prevention here. Both variants with full or judged authority met the controlled criterion on both Othello panels. The Connect Four judge gained 13 and 11, losing 3 on each, and scored 51.05% [49.90, 52.20] and 51.29% [50.21, 52.38]. Only B cleared the original controlled criterion.

The four deterministic 50% random controls averaged 50.5%, 51.3%, 50.0%, 49.0% acceptance on the four challenge sets in table order. The training-rate controls averaged 31.0%, 30.1%, 5.2%, 5.6%. Whole-game paths diverge, so these are sensitivity controls. Exact rate matching applies to the first-move comparisons. The primary judge scored +1.31, +1.65, +0.95 and +0.82 pp over the 50% controls across paired starts. Only Othello B excluded zero. A quarter weight on Othello A and half weight on Othello B each picked one third move. Their actual outcomes are recorded separately.

## What information mattered? · JUDGE-005, 007, 009

Advantage over equal-count random choice at half acceptance, in points per 100 disagreements.

| Ranking evidence | Othello A / B | Connect Four A / B |
|---|---:|---:|
| Margin and phase inputs | −0.44 / −0.49 | −0.44 / −0.59 |
| Plus signed competing contributions | −0.34 / −1.56 | −2.29 / −0.39 |
| Plus ranks and local observations | +1.71 / +0.78 | +6.79 / +5.76 |
| Frozen expanded judge from the other game | +0.24 / +1.76 | −0.24 / +1.46 |
| Exploratory low switching threshold first | +0.93 / 0.00 | −1.42 / −1.17 |

All three individual Connect Four fits ranked above random on both panels (+3.08 to +6.84). The Othello fits ranged from −0.05 to +2.00. Direct transfer failed the two-panel criterion in both directions. The common procedure was retrained separately in each game. Input scales and score partitions differ.

**Mechanism check on the new Connect Four panel.** Removing the 16 local differences and refitting on identical bootstraps reduced ranking advantage from +7.60 to +1.28. The paired difference was +6.32 [5.22, 8.11]. Local differences alone gave +7.73, with expanded minus local −0.12 [−0.88, 1.07]. Depth-one trees gave +6.60. Comparing occupancy around the competing destinations accounted for much of the usable ranking information. The experiment does not establish that rich attribution or deep interactions are necessary.

**Exploratory whole-policy follow-up.** Local differences alone gained 94 guarantees and lost 40, scoring 51.32%. Its score difference from expanded was +0.24 [−0.05, 0.54]. It exceeded the maximum permitted 36 observed losses by four. The 22-input and depth-one variants both had zero guarantee changes. The three separate expanded fits delivered gains/losses of 6/6, 7/5 and 57/30. The pooled result therefore needs replication across newly trained players. Replaying XII's old continuous authority on these positions gave 123 gains and 258 losses despite 51.37% against the incumbent. No thresholds were retuned.

## Can this accumulate? · JUDGE-010

Ten archived Othello first-slot updates per history were tested in order with a frozen judge. A dormant proposal contributes nothing at that board. An accepted update alters what the next one competes against. The full comparator accumulates even dormant scores. This compares complete policies, including that design difference. It is a replay of existing proposals, with no new training.

| Rule | Positive lossless steps / 60 | Longest run | Final added / missing | Final net by history, A and B | Mean paired score |
|---|---:|---:|---:|---|---:|
| All updates | 0 | 0 | 203 / 364 | −23, −39 · −19, −33 · −26, −21 | 46.18% |
| Positive mean | 2 | 1 | 180 / 268 | −1, −24 · −17, −36 · −13, +3 | 48.66% |
| Unanimous | 9 | 2 | 136 / 178 | −8, −13 · −3, −12 · −5, −1 | 48.95% |

The 60 observations reuse two panels across three histories and ten steps. The histories are the training units. Only one step gained without loss on both panels for the same history and rule (unanimous, history 0, step 5). After ten steps every unanimous run was below its starting guarantee count. The archive separates recoveries from first acquisitions by identity. Sustained preservation remains open.

## Implications

Keep proposal generation, approval and abstention independently removable. Report what approval preserves and what it foregoes. In language tasks, record the whole predictive distribution and paired change in target log loss even when the highest-ranked answer stays the same. No changes to any other project were required.

Next, freeze the observation families and test new terms and independently trained histories. Compare the local and expanded judges at the same observed loss allowance selected from autonomous continuations, then assess untouched roots. The central uncertainty is whether the learner can regulate an unfamiliar computation, especially one that usually helps.
