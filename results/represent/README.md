# Zero III · Which learned relationships transfer?

**Reusing earlier computations improved the fit to small training sets and weakened play on fresh openings.** The recursive player scored 11.13% against ARENA Direct. The same table budget reading the board directly scored 18.60%. The paired difference was −7.47 percentage points, with a 95% interval of −9.96 to −4.98.

[Explore the 256 tables and their effects](inspect.html) · [Protocol](protocol.md) · [Methods and reproduction](methods.md) · [All scores](scores.csv) · [Decision accuracy](accuracy.csv)

This was a privileged-teacher diagnostic. The initial targets were 85% on held-out consequential decisions, 85% on the public solver benchmark and 40% against ARENA Direct. **No player met all three.** All inference was search-free. The solver-trained weights remain in ignored diagnostic storage. No autonomous retraining or promotion followed.

## REPRESENT-010 · Independent matches

The [frozen entrants](players.sha256) played 12,288 games against ARENA Direct, each from the same 512 fresh six-ply starts in both colours. The grid referee verified every transcript and consistency on 84,145 distinct opponent prefixes. Each player scored a point per win and half per draw. The 256 reserved confirmation openings are untouched.

| Player | Training | Held out | Public solver | Fresh opponent turns | vs ARENA Direct |
|---|---:|---:|---:|---:|---:|
| Previous 576, exact ranking | 75.44% | 77.02% | 74.69% | 77.45% | 21.09% |
| Previous 576, visit imitation | 72.35% | 74.73% | 75.12% | 77.84% | **25.44%** |
| Additive cells | 66.82% | 68.30% | 49.95% | 64.00% | 6.74% |
| Local joint tables | 84.10% | 81.96% | 68.58% | 76.83% | 20.75% |
| Whole-board tables | 82.96% | 80.90% | 66.17% | 74.70% | 18.60% |
| Forced separation | 83.02% | 79.84% | 65.03% | 74.28% | 17.92% |
| Recursive tables | 83.64% | 75.73% | 57.76% | 70.38% | 11.13% |
| Column-specific tables | 80.51% | 77.66% | 59.27% | 71.67% | 13.72% |
| Recursive, first 64 | 76.04% | 73.30% | 53.72% | 67.54% | 9.08% |
| Neural 306011 | 98.79% | 85.45% | 77.08% | 83.36% | 31.20% |
| Neural 306012 | 98.31% | 86.43% | 77.15% | 83.06% | **32.52%** |
| Neural 306013 | 98.57% | 85.31% | 77.43% | 83.90% | 32.23% |

Accuracy counts only decisions where legal actions differ in perfect-play outcome. The four columns respectively cover 35,691 original training occurrences, 3,581 held-out self-play boards, 6,705 public cases and 4,328 consequential positions among 8,549 fresh prefixes where ARENA had the turn against the recursive player. ARENA itself got 87.06% on those consequential positions. Other players' choices there are counterfactual. The held-out and public populations have been used in prior studies. The opponent-conditioned population is specific to these matches.

The primary player recorded 92 wins, 44 draws and 888 losses. After excluding pairs where a later decision in either player's games overlapped a training board, 448 pairs remained. The paired difference was −7.03 points (−9.69 to −4.37). [Opening scores](paired.csv) · [Games with ARENA listed first](matches.txt)

**Evidence sufficiency.** All three small networks surpassed the 85% self-play transfer target on the same examples and preference labels. None reached 78% on the public panel or 33% in the matches. The available labels support stronger transfer than these table players achieved. They leave open how much the learner, training distribution and computational structure each contribute. The neural controls had a different optimiser and training cost. These comparisons cannot establish a general neural advantage.

## REPRESENT-001 · Simultaneous decisions at increasing scale

![Training and held-out accuracy with fixed execution budgets](transfer.svg)

With 32 games per history the recursive learner ranked every acceptable action strictly above every inferior action on all 2,048 oriented training cases. It got just 55.60% of held-out decisions right. At 1,024 games per history it chose an optimal move on 59,627 of 71,382 oriented training cases. It ordered the entire acceptable set correctly on 45,533. These are achieved counts under one player, providing lower bounds on simultaneous expressibility. The training column above uses the original orientations to align with the earlier study. [Both orientations and strict rankings](capacity.csv)

### Can reweighting close the gap?

In a [secondary test](secondary.md) we held the learned table addresses and intermediate signal codes fixed. Sixteen joint sweeps refitted the numerical score of every entry. Each sweep lowered the penalised training loss. The recursive version needs the original routing codes even when its scores change.

| Diagnostic | Training | Held out | Public solver |
|---|---:|---:|---:|
| Whole, before | 82.96% | 80.90% | 66.17% |
| Whole, refitted | 90.26% | **83.24%** | **76.06%** |
| Recursive, before | 83.64% | 75.73% | 57.76% |
| Recursive, refitted | **90.44%** | 75.48% | 60.07% |

**Nearly equal training accuracy hid a 7.76-point transfer gap and a 15.99-point public gap.** These numerical refits were excluded from the championship before assessment. We tested their playing strength separately below. [Objective by sweep](refit.csv)

## REPRESENT-002–006 · What did extra context buy?

Joint tables learned conditional scores by combining four observations. The additive cell control summed independent contributions from four observations in the same file format. The older 576-slot player already combined observations inside its templates, so it is a separate baseline.

Local joint tables beat the additive cell control by 13.66 points on held-out self-play. Allowing all offsets reduced that accuracy by 1.06 points. Requiring widely separated inputs reduced it further. Local tables scored 2.15 points higher than the whole-board control in games, with an exploratory interval of −0.23 to +4.53. These results give no clear reason to force long-range interactions.

| Representation | Raw score and reference bytes | Median CPU per board |
|---|---:|---:|
| Local | 264,192 | 11.09 µs |
| Whole | 264,192 | 11.04 µs |
| Separated | 264,192 | 11.25 µs |
| Recursive | 264,192 | 13.64 µs |
| Short recursive | 66,048 | 6.99 µs |
| Neural controls | 228,412 | 286–320 µs |

The four full models above perform the same number of table lookups and input reads. Recursive dependencies still cost processor time. Neural timings use single-board Python/PyTorch with prepared planes. Rust computes observations from board state. These timings describe the tested implementations. [Cost measurements](cost.csv)

## REPRESENT-007–009 · Reuse, simplification and transfer

The recursive fit created 649 references to 205 earlier tables. Of those sources, 119 had at least two readers. The longest chain reached 49 levels. Giving each column a separate slice of the whole-board budget reduced held-out accuracy from 80.90% to 77.66%, with fewer active tables per action.

**The intermediate signals matter.** Preserving every score but feeding a neutral code to all downstream readers lowered held-out accuracy from 75.73% to 65.23%. The player lost 667 correct decisions and recovered 291. This measures the role of those signals inside the fitted player. The separately trained whole-board control performed better than either version.

[Table 8](inspect.html) was the earliest of the three sources with 19 direct readers. The intervention preserves its own score and cuts only its outgoing signal. The counts below describe the effect of keeping that signal available.

| Panel | Decisions helped | Decisions harmed | Net |
|---|---:|---:|---:|
| Training | 3,540 | 1,170 | +2,370 |
| Held out | 304 | 202 | +102 |
| Public | 564 | 575 | −11 |
| Fresh opponent turns | 337 | 267 | +70 |

Of 191 sources with a net training benefit, 124 remained positive on held-out boards, 102 on the public panel and 161 on fresh opponent turns. On the public panel 83 turned negative and six were neutral. The rank correlation of net training effect with test effect was 0.58, 0.15 and 0.49 respectively. Related outputs can damage the same decisions. Their effects cannot be summed. [Intervention data](links-exam.csv) · [Transfer summary](link-transfer.csv) · [Inputs and readers](graph.csv)

Exact packing took the whole-board file to 178,124 bytes and the recursive file to 248,304 bytes. Separately, merging identical subtrees and eliminating constant branches reduced four reads per table to 3.39 and 3.90 respectively under uniformly distributed addresses. All 393,216 addresses across six models reproduced their original score bits. The dense evaluator supplied the match timings. The hypothesis that more evidence produces a smaller executable structure did not hold here. [Structure by size](structure.csv) · [Exact reduction](reduced.csv)

## Exploratory follow-up · Do the joint refits play better?

After the championship, we [reserved a second comparison](followup.md) on 256 further openings in both colours. We added the same joint refit to the local architecture before playing. Across these 3,584 games the strongest observed non-neural result was 26.17%. The prior visit reference scored 25.29% on these starts.

| Architecture | Before | After | Paired change in points | 95% interval |
|---|---:|---:|---:|---:|
| Local | 22.66% | 25.98% | +3.32 | −0.42 to +7.06 |
| Whole | 23.54% | 26.17% | +2.64 | −1.50 to +6.78 |
| Recursive | 10.55% | 11.33% | +0.78 | −2.26 to +3.82 |

The whole-board refit scored 0.88 points above visit imitation (−3.47 to +5.23). The local refit scored 0.68 points above visits (−3.34 to +4.71). Each comparison leaves considerable uncertainty. The [local refit](extra-local.csv) reached 83.80% on held-out consequential decisions, 74.17% on the public benchmark and 79.55% on the same fresh opponent-turn sample as above. [Paired results](extra-scores.csv) · [Games](extra-games.txt)

## Decision

Keep the privileged boundary intact. The most informative next comparison would hold the score-fitting procedure and board inputs fixed while limiting the depth of reuse. Measure whether shallow reusable outputs preserve the local model’s transfer while improving complete games. Keep visit imitation as the competitive control and require the joint targets before starting autonomous training from scratch.
