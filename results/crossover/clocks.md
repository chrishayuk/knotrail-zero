# What does more time buy?

[Competition](README.md) · [Exact counts and CPU](clock.csv) · [Audit](../../scripts/crossover-audit.py)

![Score against ARENA by CPU allowance](ladder.svg)

## Matched simulations and corrected clocks

With 16 simulations per side, Guided scored 26.95% over 256 games. With 100 per side, it scored 28.13% over 64 games. Both neural searches used the frozen ARENA network with the local search code. A simulation includes expanding the root. Each model also has its own evaluation cost, tree traversal and tie handling. The CPU clock controls the time spent thinking, independently of simulation count.

For the first 10 ms experiment both sides finished the last simulation after the time limit. Guided scored 44.34% and used 10.028 ms per move. ARENA used 10.606 ms. Champion scored 43.75% against ARENA on that clock. The mean allowance difference was material. No adjustment was applied to the observed points.

We then played a **new ladder** with Guided. Each side receives another allowance on each of its turns. All CPU spent on previous decisions in the same game is deducted, including overshoots. Each turn must still produce a move. There is no clock transfer between colours or games. The uncorrected run guaranteed at least two simulations. The new run allows a decision immediately after evaluating the root. At 1 ms, 98.09% of the neural moves consumed just that first simulation and even that exceeded the allowance on average. Treat this rung as a latency limit.

Measured CPU includes search and move selection in one process per player, excluding interprocess communication, model loading and board reconstruction. These are process CPU budgets on a shared Mac, without GPU acceleration. They do not represent wall-clock latency. In particular, a game at one CPU second per decision took substantially longer in real time under load.

| Allowance | Games | Guided W/D/L | Score ± margin | Actual CPU ms, Guided / ARENA | Median simulations, Guided / ARENA | Mean simulations, Guided / ARENA |
|---|---:|---:|---:|---:|---:|---:|
| 1 ms | 128 | 50/9/69 | 42.58% ± 7.38 pp | 1.000 / 1.199 | 98.0 / 1.0 | 344.5 / 1.0 |
| 5 ms | 128 | 54/6/68 | 44.53% ± 7.03 pp | 5.000 / 5.012 | 568.5 / 5.0 | 2,245.7 / 94.7 |
| 10 ms | 256 | 103/20/133 | 44.14% ± 4.91 pp | 10.001 / 10.007 | 1,508.5 / 13.0 | 5,752.3 / 369.1 |
| 25 ms | 128 | 58/10/60 | 49.22% ± 6.90 pp | 25.001 / 25.004 | 4,080.0 / 24.0 | 12,829.5 / 853.9 |
| 100 ms | 128 | 63/2/63 | 50.00% ± 7.94 pp | 100.001 / 100.005 | 32,785.5 / 97.0 | 54,584.5 / 4,208.6 |
| 1,000 ms | 32 | 18/1/13 | 57.81% ± 13.94 pp | 1,000.001 / 1,000.001 | 606,483.0 / 1,492.0 | 659,297.5 / 50,509.2 |

At one second the 18 wins, one draw and 13 losses give the only point estimate above 50%. The approximate interval is 43.87% to 71.75%. On these same 16 openings Guided also scored 51.56% at both 1 ms and 100 ms. The smaller sample is sensitive to which openings were included.

At 10 ms, carrying the excess forward narrowed the actual mean CPU difference to about six microseconds. Guided reached 44.14%, 5.86 points short of parity. The 0.20 point change from the original trial is small compared with opening variation. At 100 ms there were 63 wins, two draws and 63 losses for Guided. An even score over this sample is compatible with an advantage for either side.

Simulation counts include repeated visits to terminal states. A terminal hit can cost very little and require no model evaluation. This explains why high means can exceed medians by a large factor. Counts are neither unique positions nor network calls. Throughput helps explain why the fixed-clock comparison is closer, but throughput alone does not identify what decisions changed.

### Are the rungs comparable?

Openings are nested. Every clock played the first 16 pairs. Through 100 ms each played at least the first 64. Only the 10 ms clock used all 128 pairs. On the common 64 pairs, scores were 42.58%, 44.53%, 43.75%, 49.22% and 50.00% from 1 through 100 ms. Relative to 10 ms, the paired changes were +5.47 ± 5.92 points at 25 ms and +6.25 ± 7.79 at 100 ms. Neither difference excludes zero. The CSV includes the smaller common subset for all six rungs.

Margins are 1.96 standard errors over opening-pair scores. They describe approximate opening variation for a single timed run of frozen players. Related positions, timing variation, multiple comparisons and the small top sample limit inference. The ladder cannot establish a precise crossover time.
