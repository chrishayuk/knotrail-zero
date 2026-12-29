# Zero against ARENA Education

**ARENA Direct won the search-free comparison.** Zero Guided at 100 simulations had a small numerical lead on a public solver examination, yet lost to the same opponent in play. The biggest net deficit arose in the first eight plies after the shared six-move opening.

[Clock ladder](clocks.md) · [Explore all 256 games offline](review.html) · [Opening interventions](opening.md) · [Fixed budget and learning from search](opening.md#reallocating-a-fixed-cpu-budget) · [Three training seeds](learning.md) · [Reproduction](methods.md)

## The six clocks

![Corrected clock comparison](ladder.svg)

The new clock deducts earlier overruns from the next turn. Guided scored 44.14% at 10 ms, 49.22% at 25 ms and exactly 50.00% at 100 ms. At one second it scored 57.81% on 32 games. That last sample is too small to locate a reliable crossover. See [actual simulation counts, timings and uncertainty](clocks.md).

## What the players knew

The external opponent uses [ARENA Education's independently trained 612,622-parameter Connect Four checkpoint](https://huggingface.co/arena-education/2.5-alphazero-connect4-weights). We reproduced its published direct accuracy to the reported precision, 6,026/6,705. The model is frozen. For games with neural search, we wrap its policy and value heads in our local PUCT search. The weights and training are external. The competitive search results describe this implementation on this Mac. DeepMind's own systems were never tested.

The [public examination](https://huggingface.co/datasets/arena-education/connect4-pons-eval) gives the exact outcome class of each move. All positions have at least two different attainable outcomes. A win of any length counts equally. Solver assessments were kept out of training and match play.

| Player | Simulations | Optimal moves | Accuracy | Score vs ARENA Direct | Model bytes | CPU per move |
|---|---:|---:|---:|---:|---:|---:|
| 256-game pilot | 0 | 4,262 | 63.56% | 11.72% | 7,544 | 1.7 µs |
| Zero Direct | 0 | 4,924 | 73.44% | 21.48% | 32,136 | 6.4 µs |
| Zero Guided | 100 | 6,081 | **90.69%** | 42.58% | 48,034 | 688 µs |
| Zero Champion | 100 | 5,999 | 89.47% | 42.97% | 57,644 | 717 µs |
| ARENA Direct | 0 | 6,026 | 89.87% | — | 2,469,991 | 1,311 µs |
| Conventional MCTS | 100 | 5,543 | 82.67% | 20.90% | — | — |

[Choices in examination order](reference-pons.txt) · [Game records](reference-games.txt) · [Timing samples](cost.txt)

CPU is the average of three warm single-board passes over the same 384 sampled positions. It excludes model loading, parsing and communication. The Python cost includes encoding the board planes and selecting a legal move. The different serialisations and runtimes matter. These results compare the tested implementations. The exact solver was a referee, and these figures do not measure playing strength against perfect defence from the empty board.

The players agreed in correctness on 5,696 successes and 294 failures. Guided alone solved 385 positions and ARENA alone solved 330. The difference is +0.82 percentage points with a nominal paired interval of about +0.04 to +1.60 points and an exact two-sided McNemar p-value of 0.0434. Related game positions and exploratory comparisons make this weak evidence for superiority on new positions. The public score crosses the 90% threshold only with search.

## Why the result changes in play

We played both colours on 128 six-ply openings. Guided won 100, drew 18 and lost 138. We then used [Pascal Pons' exact solver](https://github.com/PascalPons/connect4) to label **every pre-move prefix**. There were 5,869 turns and 5,587 distinct move prefixes. Of those, 2,587 offered consequential choices. We asked all three players to decide on every one of these prefixes, including positions where the other side actually moved. A transposition can appear multiple times. Only two board identities after reflection also occurred in the public examination.

| Stones already played | Consequential prefixes | Zero Direct | Guided 100 | ARENA Direct |
|---|---:|---:|---:|---:|
| 6–13 | 852 | 63.97% | 70.89% | **79.81%** |
| 14–27 | 1,246 | 71.35% | 81.30% | **87.72%** |
| 28 or more | 489 | 89.16% | **98.16%** | 97.75% |
| All | 2,587 | 72.28% | 81.06% | **87.01%** |

The public mix contains 5,837 winning positions out of 6,705. It includes earlier and later positions than many games reach. Guided also trailed early on that set, 82.58% vs 84.64% through ply 13. Its larger gains later more than compensated there. On the competitive sample it trailed even within the middle phase. The two players generated that sample together. A change in the proportions of game phases alone cannot explain the reversal.

| Population and player | Win → draw | Win → loss | Draw → loss |
|---|---:|---:|---:|
| Public, Guided | 195 | 260 | 169 |
| Public, ARENA | 184 | 318 | 177 |
| Same match prefixes, Guided | 123 | 249 | 118 |
| Same match prefixes, ARENA | 80 | 171 | 85 |
| Actually played, Guided | 57 | 111 | 64 |
| Actually played, ARENA | 50 | 103 | 49 |

**The score gap can be accounted for exactly.** Start with 128 points per player under perfect play because each opening is played both ways. A fall of one outcome class costs half a point, and a win turned into a loss costs one. Subsequent mistakes can return points. In the first phase Guided conceded 100.5 points to ARENA's 82.5, a deficit of 18. It conceded another 4 net points in the middle and regained 3 late. Guided ended with 109 points, exactly 19 below parity. These phase totals telescope across all turns, including recoveries. They do not assume independent mistakes.

Each side began 116 games with a theoretical win. Guided converted 70 (60.3%) and ARENA converted 86 (74.1%). These are conversions against each other, without a guarantee against every defence. Guided was first to surrender a theoretical win in 83 games and ARENA in 65. In 108 games neither surrendered a win. Looking back for the first surrendered win that the same player never regained, the counts were 71 for Guided and 51 for ARENA. Of Guided's 138 losses, 57 never offered an escape from the initial lost position. The last drop to a loss occurred in 42 early positions, 39 middle positions and zero late positions in the other 81 games.

The [interactive replay](review.html) shows the exact alternatives, which player moved, both players' counterfactual suggestions and every mistake. Columns in the viewer start at one. [Recorded labels](played.txt) use zero-based columns.
