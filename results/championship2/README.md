# Championship II · Zero III versus ARENA

**Private review copy.** The frozen Guided player scored **58.45%** at one process CPU second per move. Its paired 95% interval was **56.24–60.66%**. It won 556 games, drew 85 and lost 383. This meets the [predeclared criterion](protocol.md) on 512 fresh six-move openings in both colours. The opponent is the independently trained ARENA Education Connect Four network with the project's local PUCT implementation. The result applies to this opponent and hardware.

Direct showed the largest gain. It rose from **23.24% to 35.55%** against ARENA Direct on the same openings. The new Guided root recovered a smaller part of that improvement in fixed-work play. Its clock result reproduces the earlier advantage over ARENA. Championship I scored 57.91% on a different panel under different machine load. A 0.54-point difference between editions cannot establish an improvement at one second.

## The clock championship

| Per move | Games | Zero score | Paired 95% interval | Median simulations, Zero / ARENA |
|---|---:|---:|---:|---:|
| Direct | 1,024 | 35.55% | 33.19–37.90% | 0 / 0 |
| 25 ms | 512 | 46.88% | 43.24–50.51% | 5,744 / 29 |
| 100 ms | 1,024 | 50.05% | 47.62–52.47% | 45,313 / 134 |
| 250 ms | 1,024 | 54.88% | 52.52–57.25% | 148,236 / 363 |
| 500 ms | 1,024 | 56.30% | 54.08–58.52% | 326,913 / 778 |
| 1 second | 1,024 | 58.45% | 56.24–60.66% | 710,446 / 1,800 |

[Scores by seat](scores.csv) · [Pair scores](paired.csv) · [CPU and simulations](timing.csv) · [Within-panel differences](changes.csv)

Timed games consumed 13.12 process CPU hours in total. Mean one-second turns took 1,000.0025 ms for Zero and 1,000.0013 ms for ARENA. Each clock carries overrun within a game. CPU excludes startup, IPC and position reconstruction. Zero includes tree release. ARENA returns before Python releases the tree. Both engines count repeated terminal visits. Simulation counts therefore include work of very different cost. The machine was shared with other workloads.

Each win earns one point and a draw earns half. Intervals use the mean of both colours per opening and 1.96 sample standard errors across openings. They reflect opening variability conditional on the frozen players and this run. The one-second comparison is primary. All other comparisons are exploratory, without a multiple-comparison adjustment. The first 256 pairs supply the 25 ms event. The separate confirmation reserve supplied no games.

## How much did the new policy help?

The [supplemental controls](controls.csv) replay both editions against ARENA on all 512 pairs, including the same Zero III Direct games as above. The differences pair both colours and both editions by opening.

| Zero / ARENA simulations | Original | Zero III | Change in points | Paired 95% interval for change |
|---|---:|---:|---:|---:|
| 0 / 0 | 23.24% | 35.55% | +12.30 | +9.54 to +15.07 |
| 100 / 0 | 40.33% | 43.31% | +2.98 | +0.66 to +5.29 |
| 16 / 16 | 29.35% | 31.54% | +2.20 | −0.03 to +4.42 |

Each new player also faced its own original counterpart on 1,024 games. Direct scored **66.46%** (64.28–68.63%), Guided **52.64%** (50.55–54.72%) and Champion **51.95%** (50.18–53.73%). Both search configurations used 100 simulations. These duels compare equal simulation counts. They do not equalise CPU.

## Solver and conventional opponents

[6,705 decisions per player](solver.csv) · [Disagreements with ARENA](paired-solver.csv) · [Ladder differences](ladder-changes.csv) · [Match records](matches.csv)

| Configuration | Original solver | Zero III solver | Against MCTS 100 | Against MCTS 1,000 |
|---|---:|---:|---:|---:|
| Direct | 73.44% | 89.08% | 76.04% | 46.35% |
| Guided | 90.69% | 91.41% | 80.73% | 50.65% |
| Champion | 89.47% | 90.20% | 77.34% | 51.56% |

The solver benchmark counts moves attaining the best available win, draw or loss class. ARENA Direct reproduced 6,026/6,705 (89.87%). The benchmark supplied no training targets. Ladder results in the last two columns are for Zero III. Each rung used the same first 192 pairs across six configurations with shared seat and game seeds. Compared with its predecessor, Guided gained 0.26 points versus MCTS 1,000 (−3.64 to +4.16). There is little evidence of a large change there.

The [18-player round robin](standings.csv) used the first 64 pairs against every opponent. Guided III led at 63.12%, Champion III followed at 62.94% and the original Champion scored 62.75%. The margin is too small to identify a clear winner. Champion is the name of the frozen configuration. League intervals group all opponents at the same opening before computing uncertainty.

## What played

The player freeze is 7ad7679. Direct is the autonomous compact mixed model with its learned filter and distinct-cell refinement. It reproduced all 27,784 recorded DISCOVER holdout choices. Its executable needs no historical games, search, solver or neural weights. Guided and Champion retain their respective Championship I interior policy and value models. They blend the new policy into the root at 50% and 25%, then select among eligible root moves. This tests root integration. It leaves the deeper search representation unchanged.

An independent grid referee checked all 49,536 game records. These comprise 19,584 round-robin games, 16,128 ladder games, 3,072 edition duels, 5,632 Direct and timed games and 5,120 additional control games. Several events intentionally share openings, and some deterministic games repeat. The number of records is not an independent sample size.

[Reproduce](../../championship2/README.md) · [Player and protocol hashes](protocol.sha256) · [Championship I](../clock-cup/README.md) · [Discovery](../discover/README.md)

Keep the original tag and results. This edition awaits review. The live site has no dependency on this directory.
