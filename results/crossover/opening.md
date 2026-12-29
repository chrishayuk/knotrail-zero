# Where extra search helps

[Full comparison](README.md) · [Move choices](opening.txt) · [Handoff games](handoff.txt)

## Decisions before moves 1–8

We sampled 697 legal prefixes independently of player recommendations, starting with the empty board, all distinct one- and two-stone boards and up to 128 distinct boards per later depth through seven stones. We excluded terminal states. Of these, 512 allowed a change in theoretical outcome. Early trees are small. Counting mirrors once leaves 455 board identities, of which 164 are also in the public benchmark. Treat this as a separately generated diagnostic.

| Position sample | Choices | Direct | Guided 16 | Guided 100 | Guided 300 | Guided 1,000 | ARENA Direct |
|---|---:|---:|---:|---:|---:|---:|---:|
| Before moves 1–8 | 512 | 72.07% | 75.20% | 76.56% | 77.93% | 81.05% | 80.08% |
| Match, 6–13 stones | 852 | 63.97% | 69.13% | 70.89% | 73.59% | 75.00% | 79.81% |
| Match, 14–27 stones | 1,246 | 71.35% | 77.61% | 81.30% | 84.51% | 87.88% | 87.72% |
| Match, 28+ stones | 489 | 89.16% | 94.68% | 98.16% | 99.39% | 99.80% | 97.75% |

In all rows the solver judges the move from the current position. On the actual early match prefixes, switching to uniform priors throughout the search at 100 simulations corrected 95 mistakes and introduced 87, giving 71.83%. Removing learned value corrected 44 and introduced 104, giving 63.85%. On the separately generated openings, uniform priors corrected 32 and broke 48, and neutral value corrected 16 and broke 46. Neither removal provides a reliable general repair. Exact terminal outcomes remain available in both interventions.

## Handoff controls

The six starting moves are fixed. The first eight decisions mean the next eight moves **by that seat**, through stone 22 if the game lasts that long. The other side always uses the same player throughout. Each row contains 256 games. Percentages belong to the player in the first column.

| First eight decisions → remainder | Opponent | Score | Change against same opponent |
|---|---|---:|---:|
| Guided 100 throughout | ARENA Direct | 42.58% | — |
| ARENA Direct → Guided 100 | ARENA Direct | 46.68% | +4.10 ± 6.24 pp |
| Guided 1,000 → Guided 100 | ARENA Direct | **49.22%** | +6.64 ± 5.26 pp |
| ARENA Direct throughout | Guided 100 | 57.42% | — |
| Guided 100 → ARENA Direct | Guided 100 | 49.61% | −7.81 ± 5.18 pp |

Margins are approximate 1.96 standard errors on changes paired by opening, with both colours together. Identical players scored 50% both ways. The eight-decision interventions include part of the middle phase. Extra search spent extra CPU. The score at 1,000 simulations left the observed gap to parity at 0.78 points. It does not establish an advantage over borrowing the opening or prove parity.

## Case 100 from the earlier endgame examination

That example uses a separate population. We crossed learned or neutral inputs for the root prior, root initial values, deeper priors and deeper values. All [16 combinations](case100.txt) used the same board, and every root and column-six reply was scored independently by the solver. The unmodified player reproduced the original result.

At 10,000 simulations the learned search spent 9,430 visits on losing column 6 and just 161 and 10 on winning columns 1 and 7. After 6, the only winning reply for the opponent was 1. It received 85 visits. Two drawing replies received 4,148 and 3,310. The unmodified search gave the refutation a negative mean from the responder's viewpoint.

Keeping the root unchanged and making the **deeper** move priors uniform produced winning column 1 at all three budgets, with 9,231 visits at 10,000. Keeping all deeper inputs and changing only the root prior also rescued the decision at 10,000. Clearing only the initial root values did not. This localises sensitivity to search allocation. It does not show that a particular template encodes a false belief.

## Reallocating a fixed CPU budget

The extra 900 simulations in the handoff trial were free to the player. What if it has to pay for them later? We replayed the 5,587 distinct prefixes from the Guided 100 versus ARENA Direct games. Each pass had **5.587 CPU seconds** in total. Uniform assigned 1 ms per decision. The alternative assigned time in the ratio 1,000 / 500 / 250 / 100 for 6–13, 14–21, 22–27 and 28+ stones. We deducted time already spent, shuffled the positions twice and reversed the order of the treatments. All four runs finished within 20 microseconds of the same budget.

| Pass | Time allocation | Early / 852 | Middle / 1,246 | Late / 489 | Optimal / 2,587 |
|---|---|---:|---:|---:|---:|
| 1 | Uniform | 591 | 1,013 | 486 | 2,090 |
| 1 | More early | 608 | 1,012 | 469 | 2,089 |
| 2 | Uniform | 589 | 1,012 | 486 | 2,087 |
| 2 | More early | 606 | 1,004 | 466 | 2,076 |

Giving early moves more time gained 17 correct decisions in each pass. The late phase lost 17 and 20. These are paired measurements on the same positions. The earlier moves could not change which positions came next. Whether a learned allocation can improve match results remains open.

[Allocation code](../../neural/allocation.py) · [Choices, simulations and CPU](allocation.txt)

## Can the cheaper player learn from deeper search?

On the 512 consequential early positions, Guided 100 and Guided 1,000 disagreed 122 times. In 46 cases deeper search improved the exact game outcome, in 19 it worsened it, and in 57 it left it unchanged. On the 2,587 consequential match prefixes the corresponding counts were 200, 71 and 238. Disagreement alone gives a noisy teaching signal.

We generated separate training examples from generations 29–31 of each of the three 1,024-game self-play histories. We used distinct boards with 9–13 stones in each history. The frozen Guided player picked a different move after continuing the same search from 100 to 1,000 simulations on 60/341, 73/367 and 92/385 boards. No solver, opponent or examination answers entered the fit.

Each experimental copy received one policy refit on the existing terms. We left evaluation fixed. Within a seed, all three treatments used the same number of examples. Targeted used the deeper visit distributions on disagreements. Shallow used the same boards and the earlier distributions. Uniform used deeper distributions on a random subset of the entire pool. The baseline stayed frozen.

| Fit | Direct solver | Guided 100 solver | Direct vs ARENA Direct | Guided 100 vs ARENA Direct |
|---|---:|---:|---:|---:|
| Original | 73.43% | 90.69% | 21.48% | 42.58% |
| Targeted | 71.28% | 90.20% | 14.26% | 38.48% |
| Shallow | 73.07% | 90.35% | 17.19% | 41.67% |
| Uniform | 71.89% | 90.09% | 15.89% | 39.13% |

The table averages three refits per treatment. After fitting, we excluded two public examination positions matching the source pool in either orientation for all players, leaving 6,703. Each match used the same 128 opening pairs. On the separate 512 consequential early positions, targeted Guided averaged 388 correct against the original 392. All three targeted refits scored below the original in play in both modes. We kept the reference players unchanged. This tests one refit on disagreements, leaving open whether learning which disagreements matter would help.

[Source selection and fit](../../examples/teacher.rs) · [Evaluation](../../neural/teacher.py) · [Recompute per-seed scores](../../scripts/crossover-audit.py)
