# Three frozen Connect Four references

[Zero Direct](direct.model) is the reflected generation 15 repair from seed 3. [Zero Guided](guided.model) combines that policy with the reflected consolidated value from window 6, seed 101. [Zero Champion](champion.model) reflects both parts of the consolidated seed 101 checkpoint. They reproduce `pooled-3`, `joint-mirror` and `mirror-ema` in the [tournament](../tournament/README.md). Direct uses no simulations. Guided and Champion default to 100. Each can play either colour in [Arena](../../arena/README.md).

## Does the 10× result survive?

**Yes on the four-move population.** Guided 100 scored 57.81% against conventional rollout MCTS 1,000 over [14,406 games](ten.txt). All 2,401 four-move sequences were played both ways on each of three fresh streams. The scores were 57.56%, 58.16% and 57.69%. There were 7,821 wins, 1,013 draws and 5,572 losses. The approximate margin across sequences was ±0.82 points. These sequences overlap earlier tests and can transpose. This repeats the opponent randomness on one frozen model.

Guided averaged 548 µs per move against 485 µs, 13% more CPU. In particular, 10× the rollouts does not mean 10× the compute.

## Thinking longer on different boards

We selected 384 [six-ply positions](openings.txt) by shuffling legal sequences with seed 245000 and taking the first occurrence per board or mirror, skipping self-reflections. Each cell below covers 768 games, both colours. All moves start from empty search trees. No training uses these games.

| Guided simulations | [Score vs 1,000](scaling.txt) | Approximate margin | Guided CPU per move | Opponent CPU per move |
|---:|---:|---:|---:|---:|
| 100 | 54.56% | ±3.03 pp | 440 µs | 385 µs |
| 300 | 59.70% | ±3.11 pp | 1,402 µs | 449 µs |
| 1,000 | 68.88% | ±2.92 pp | 4,393 µs | 472 µs |
| 10,000 | 77.73% | ±2.70 pp | 33,642 µs | 471 µs |

The [clock comparison](clock.txt) used one common time allowance per move. We check thread CPU between completed simulations after a minimum of two. Mean use for Guided and conventional MCTS was 255/258, 1,008/1,022 and 3,015/3,055 µs respectively.

| Allowance | Guided | Champion | Original consolidated control |
|---|---:|---:|---:|
| 250 µs | 62.63% | 59.38% | 57.94% |
| 1 ms | 53.26% | 51.82% | 49.02% |
| 3 ms | 51.11% | 50.72% | 48.89% |

At 3 ms the approximate Guided interval includes parity. Opening population, random streams and machine load all differ from the earlier 1 ms result. This experiment cannot attribute the difference to any one cause.

## Training histories

[Independent archived fits](replicas.txt) use the same construction applied to disjoint seed pairs. The first number in each pair is the repair seed. The second supplies the consolidated checkpoint. Champion only uses the latter and Direct only the former. This tests transfer of the recipe to other completed histories. It does not independently repeat the original model-selection campaign.

| Seeds | Direct vs 100 | Guided vs 100 | Champion vs 100 | Guided vs 1,000 | Champion vs 1,000 |
|---|---:|---:|---:|---:|---:|
| 3 / 101 | 55.53% | 79.17% | 80.01% | 52.41% | 51.04% |
| 1 / 102 | 38.61% | 77.41% | 79.30% | 50.46% | 46.29% |
| 2 / 103 | 44.79% | 81.90% | 79.82% | 52.15% | 53.58% |

All three seeds were included. The Direct advantage did not replicate on both additional seeds. The simulation ladder and replica table use distinct streams, 245006 and 245005 respectively. At 10× the three Guided estimates in the replica block are individually close to parity.

## Five consequential errors

We replayed [all 192 endgames](accuracy.txt) and matched every recorded Guided first move. For the five mistakes we checked exact alternatives again with two solvers, collected [move details](options.txt), and changed one component at a time. Columns start at 1. The specialist column lists the proposals of the history 3 reflected bank as an external comparison. **Guided has no five-way selector.** It picks the most visited legal move using one learned prior and one value model. All correct columns are legal candidates.

| Case | Best columns | Chosen | Specialist votes | Uniform prior | Neutral evaluation | First correct after 100 | Correct continuously through 10,000 from |
|---|---|---:|---|---:|---:|---:|---:|
| 88 | 3, 7 | 5 | 7 × 5 | 3 | 7 | 106 | 106 |
| 99 | 5, 6 | 2 | 2 × 5 | 6 | 2 | 438 | 438 |
| 100 | 1, 7 | 6 | 6 once, 2 four times | 1 | 1 | Never | Never |
| 168 | 3, 4, 5 | 6 | 6 × 5 | 6 | 6 | 451 | 540 |
| 172 | 3 | 4 | 4 × 5 | 3 | 4 | 160 | 234 |

- **88** — Direct already preferred winning column 7. Search allocated 35 visits to losing column 5, versus 29 each to 3 and 7. Column 3 had the highest final mean of the three.
- **99** — The two winning columns started with around 10.5% combined prior mass and 9 visits between them. The heavily favoured draw received 69 visits.
- **100** — Both winning moves started with negative estimates and only 7.5% combined prior. Losing column 6 still had a positive mean at 100. Either single ablation rescued the move at 100. More simulations alone never did within this test.
- **168** — Column 5, a drawing move, had the best initial value. Losing column 6 accumulated 70 visits. Neither ablation alone helped at 100.
- **172** — The only drawing column had a lower initial value than the losing favourite. It had a better mean by 100 and still trailed on visits, 39 to 50.

Uniform prior clears the learned ordering and neutral evaluation zeros the value model. Both apply throughout the tree with the same simulation budget. They diagnose sensitivity on selected errors. They do not demonstrate a missing template or establish an across-the-board improvement.

[The five trajectories](misses.txt) also show that first recovery can be temporary. Consequential accuracy at 100, 300, 1,000 and 10,000 was 114, 114, 116 and 118 out of 119 respectively. Cases 144 and 147 regressed at 300 and 1,000. At 10,000 only case 100 was wrong.

## Reproduce

Run `python3 scripts/championship.py` to audit 38,214 paired-game results and the [diagnostics](misses.txt). Run `scripts/championship.sh` to reproduce in a new directory. Stored digits and CPU fields use the previous tournament format. Intervals use 1.96 standard errors over colour-pair scores, averaging streams by sequence before calculation. These describe opening variation, with no adjustment for transpositions or multiple comparisons. Timings and clock matches can vary.
