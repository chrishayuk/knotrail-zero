# Zero III · How well does perfect instruction transfer?

**The primary diagnostic scored 23.61% against ARENA Direct.** The 95% interval was 22.01–25.20%. The proposed 30% threshold is well outside that interval. Exact outcomes helped on other self-play boards, but the experiment gives little reason to spend another large simulation budget on improving the teacher alone.

[Protocol](protocol.md) · [All paired scores](scores.csv) · [Accuracy and mistake severity](accuracy.csv) · [Game transcripts](matches.txt) · [Reproduce](../../scripts/privileged-study.sh)

This was a privileged diagnostic before DIRECT-033. No competitive player received solver supervision. All fitted weights and training labels stay under ignored scratch paths. The 256 reserved confirmation openings remain sealed.

## The controlled comparison

Pool three histories of 1,024 games each. Use the same training positions and their reflections, the same 576 fixed slots, the same initial weights of zero and the same optimiser. For the two ranking fits change only which moves count as optimal. Report play with zero search on either side.

| Training target | Consequential training decisions | Consequential held-out decisions | Public 6,705 | Score vs ARENA Direct |
|---|---:|---:|---:|---:|
| Original Direct reference, 480 slots | 70.92% | 73.81% | 73.44% | 22.44% |
| Ordinary visit imitation | 72.35% | 74.73% | 75.12% | **25.27%** |
| Zero's estimated acceptable set | 72.50% | 74.59% | 74.24% | 23.22% |
| Perfect acceptable set, primary | 75.44% | **77.02%** | 74.69% | 23.61% |
| Probability assigned to any optimal move | **76.04%** | 76.93% | **75.91%** | 23.73% |

A consequential decision has at least two legal moves with different perfect-play outcomes. There were 35,691 such training occurrences and 3,581 held-out boards. Including positions where every legal action achieved the same result would raise the primary held-out accuracy to 89.37%. All 6,705 public cases are consequential.

Perfect labels added **87 correct decisions** on the 3,581 held-out boards relative to estimated labels. Against ARENA the paired difference was **+0.39 percentage points** (95% interval −1.47 to +2.25). Against the visit control the difference in ARENA scores was **−1.66 points** (−3.52 to +0.19). Visit imitation had the highest observed score. The comparison leaves its advantage over the primary uncertain.

### Does this depend on which vocabulary we used?

| Fit | Score | 95% interval |
|---|---:|---:|
| Pooled 480, estimated set | 23.05% | 21.41–24.68% |
| Pooled 480, perfect set | 23.44% | 21.87–25.00% |
| Pooled 480, optimal probability | 23.66% | 22.09–25.23% |
| Pooled 480, visits | 24.32% | 22.70–25.93% |
| Perfect set, 576, history 301001 alone | 23.97% | 22.37–25.58% |
| Perfect set, 576, history 301002 alone | 22.17% | 20.58–23.76% |
| Perfect set, 576, history 301003 alone | 24.34% | 22.74–25.94% |

The primary fit used the 576 terms of 301001. Each separate history used its own 576 terms. These checks share the same test openings and are correlated.

## How far does the earlier 616/618 result extend?

![Training and held-out accuracy as the training population grows](transfer.svg)

This exploratory check repeats the exact ranking fit on nested prefixes of each history. Each vocabulary was already discovered using its larger training history. The horizontal axis counts games given exact supervision. It excludes the cost of discovering those templates. The lines average the three histories equally.

| Games per history | Training | Held out |
|---:|---:|---:|
| 8 | 100.00% | 61.14% |
| 32 | 94.61% | 64.14% |
| 128 | 79.91% | 73.19% |
| 512 | 76.30% | 76.16% |
| 1,024 | 75.94% | 77.03% |

At 8 games there were only 90–99 consequential training decisions per history. At 1,024 there were 11,736–12,042. The [earlier 618 cases](../objectives/README.md) included 344 where every legal move had the same outcome. Here, even the training error on consequential moves is large. The held-out subset has a different mix of positions after duplicate removal and can score higher than training. [Counts by history](scale.csv)

Near-optimal loss under this scoring rule leaves open which other objectives or representations could do better. The observed accuracy is **not a bound on the best possible Direct policy**. Exact win/draw/loss also gives no preference between equally optimal moves that differ in difficulty against a fallible opponent.

## Where the gap is visible

After the matches, we took every distinct move prefix where ARENA had the turn against the primary player, excluding boards in the fitting set even under reflection. We solved those 21,356 prefixes and replayed the frozen Zero policies on the same inputs. Among 11,141 consequential decisions the primary got 8,623 right. ARENA got 9,650 right. The primary would turn a win directly into a loss 1,467 times, compared with 779 for ARENA.

| Stones already played | Consequential decisions | Zero, perfect set | ARENA |
|---|---:|---:|---:|
| 6–11 | 3,204 | 74.03% | 82.99% |
| 12–19 | 3,406 | 72.72% | 83.24% |
| 20+ | 4,531 | 83.29% | 91.72% |

This exploratory comparison measures a distribution produced by these two players. Several prefixes can represent the same board. The decisions are related and the Zero choices here are counterfactual. [Recorded choices](arena-actions.txt)

**Decision before DIRECT-033.** Hold the larger campaign. First compare the same exact supervision across representations on a fixed, modest subset. Check how much error persists on the training set and how much transfers to separate game families. Keep ordinary visit imitation as the competitive control. The issue is already present before introducing uncertain labels or online revision.

## Audit and reproduction

- The opening identities and [protocol](protocol.md) were committed at `fbbfa3e`. The [fit hashes](diagnostics.sha256) were committed at `591a5cd` before examining ARENA results. The comparison by phase and learning curve came later.
- [Source](../../scripts/privileged_data.py) uses the prior Guided self-play logs. It excludes public benchmark boards by identity and reflection. The 73,989 training occurrences contain 73,859 move prefixes and 69,470 distinct boards up to reflection. Pons' solver with the checked opening book supplied W/D/L for every legal move. We checked legal masks, agreement across equivalent boards and 70,821 adjacent prefixes for the change in side to move. The 7,739 held-out boards come from the remaining 128 games per stream after removing repetitions, training boards and public cases. That material has appeared in earlier diagnostics. The new head-to-head openings provide the fresh test.
- [Optimisation](../../scripts/privileged_fit.py) uses the existing [template activations](../../examples/privileged_features.rs), mirrored examples, full-batch L-BFGS with a fixed linear change of coordinates and a squared weight penalty of λ/2 with λ = 0.00001. Ranking uses mean half squared hinge loss with unit margin over optimal versus inferior pairs per board. Empty comparisons contribute zero. The estimated sets use the previous four-trial rule within 0.10 of the best mean. Visit imitation uses cross-entropy on 512-simulation teacher visits. The optimal probability fit minimises negative log total probability of the best set starting from the exact ranking fit. It is nonconvex. We checked directional derivatives. For every convex fit the gradient norm squared divided by 2λ bounds excess regularised loss below 0.00001. [Optimisation log](optimisation.csv)
- [Examination](../../neural/privileged_exam.py) loaded the original policy and 11 frozen diagnostics. All played both colours on 1,024 fresh six-ply openings, giving 24,576 games. The [grid referee](../../scripts/privileged_report.py) verified each game and consistent ARENA moves on 124,248 distinct prefixes. Transcripts list ARENA first. Scores count a draw as half a point. Intervals use 1.96 sample standard errors over opening pairs, with differences taken within each pair. They measure opening variation for fixed players.
- The primary recorded 432 wins, 103 draws and 1,513 losses. After excluding any opening pair in which either game later encountered a fitting board up to reflection or transposition, 928 pairs remained and the score was 23.81% (22.12–25.51%). Requiring the same exclusion across all twelve entrants left 843 pairs and a primary score of 24.70%. These exclusions depend on play and are sensitivity checks.
- Use the [previous assessment assets and dependencies](../zero-iii/methods.md). The runner checks prior self-play and estimated targets by hash, regenerating missing inputs if needed. It verifies scratch hashes before evaluation and compares regenerated outputs with the results in this checkout. Floating-point hashes can depend on SciPy, BLAS and hardware.

```sh
shasum -a 256 -c results/privileged/freeze.sha256
python3 scripts/test_privileged.py
scripts/privileged-study.sh
```
