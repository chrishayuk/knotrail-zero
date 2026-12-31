# Zero Foundation Championship 1

Stage 1 establishes the six frozen baselines. It tests how the existing
players compete after migration. No player was trained or promoted.
The two games have separate events with separate opponents. A point
percentage counts a draw as half. Each independent unit is a two-colour
opening pair. Intervals are nominal 95% intervals over starts at fixed fits.

[Registration](PROTOCOL.md) · [Player identities](../results/baseline.json) ·
[All matches and costs](results/events.csv) · [Paired differences](results/paired.csv) ·
[Solved positions](results/accuracy.csv) · [Notebook](../Championship.ipynb) ·
[Reproduction](REPRODUCE.md) · [Promotion process](../COMPETITION.md)

## Connect Four III

**Native ARENA won the 25 ms event.** Guided scored 43.75% [39.27, 48.23]
on 128 opening pairs. The paired difference against plain UCT on the same
starts was +1.17 percentage points [−4.68, +7.02]. There is no clear advantage
for learned guidance in this clock comparison. Both Champion and plain UCT
scored 42.58% despite different win and draw counts.

| Zero entrant | Opponent | Work per side | Pairs | W / D / L | Score |
|---|---|---|---:|---|---:|
| Guided | Native ARENA | 25 ms | 128 | 106 / 12 / 138 | 43.75% |
| Champion | Native ARENA | 25 ms | 128 | 103 / 12 / 141 | 42.58% |
| Plain UCT | Native ARENA | 25 ms | 128 | 100 / 18 / 138 | 42.58% |
| Guided | Native ARENA | 100 simulations | 128 | 70 / 19 / 167 | 31.05% |
| Champion | Native ARENA | 100 simulations | 128 | 67 / 18 / 171 | 29.69% |
| Direct | Native ARENA Direct | No search | 512 | 323 / 90 / 611 | 35.94% |

Clock events averaged 25.0005–25.0008 ms per side per decision. During the
Guided match the median turn completed 16,907 Zero simulations and 374
native ARENA simulations. Already terminal tree paths can be revisited
cheaply. Total simulation counts do not count neural evaluations. At fixed
100 simulations Guided averaged 457 µs and native ARENA 5,884 µs.
The native search matched the Python reference on 96/96 probes at each of
16 and 100 simulations, and matched 6,705/6,705 Direct actions. The
[conversion check](results/parity.json) reports small floating-point
differences. These checks cannot establish identity on every timed path.
The historical one-second Python championship is unchanged. There was no
one-second native event in this registration.

| Connect Four player | UCT 30 | 100 | 300 | 1,000 | 3,000 | 10,000 | Same role in I | Pons optimal |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Direct | 92.38 | 74.51 | 59.47 | 50.20 | 40.63 | 35.16 | 64.65 | 5,973 |
| Guided | 95.12 | 81.84 | 66.41 | 54.69 | 51.95 | 39.84 | 51.76 | 6,129 |
| Champion | 93.75 | 80.03 | 63.38 | 52.93 | 44.92 | 42.19 | 52.34 | 6,048 |

All historical comparisons use 128 pairs. Only Direct clearly outscored its
Championship I predecessor. All three I models, all three II entrants and
native ARENA reproduced every archived Pons action. The Pons denominator
is 6,705 previously published decisive positions. They test regression
on a fixed benchmark, with optimal outcome class as the criterion.

## Othello I

**Champion scored 83.79% [81.68, 85.89] against UCT 100** over 512 paired
openings. Its advantage over Guided was +5.08 points [1.95, 8.20] at this
budget. At matched 5 ms, the difference was −0.39 points [−8.63, +7.85].
The fixed-simulation result alone gives no basis for claiming that Champion
is a more efficient player.

| Othello player | UCT at 5 ms each | AlphaZero General Direct | Edax 1 | Edax 3 | Six-empty optimal |
|---|---:|---:|---:|---:|---:|
| Direct | — | 25.78 | 13.57 | 0.59 | 883 |
| Guided | 60.35 | 30.47 | 16.11 | 1.17 | 1,001 |
| Champion | 59.96 | 32.62 | 15.43 | 1.17 | 994 |

Every external opponent beat every entrant in this field. AlphaZero General
used only its direct policy, with one evaluation per turn. Edax used levels
1 and 3 with its opening book disabled. The events used 256, 256 and 128
pairs respectively. No external Othello match assumed equal CPU. The
adapter reproduced all 2,444 archived neural decisions. The [pilot](../../search-study/twin/README.md)
used just 12 external pairs per entrant and included later starts, some
generated with UCT. Its percentages cannot measure migration effects.

Two independent implementations agreed on the outcome of every legal
action on 1,024 random six-empty boards. Guided corrected 125 Direct
mistakes and spoiled seven optimal choices. Champion corrected 115 and
spoiled four. Guided and Champion use a different base fit from Direct.
These differences include the change of fit. An optimal move under
perfect continuation does not certify conversion by a fixed player.

| Othello player | UCT 30 | 100 | 300 | 1,000 | 3,000 | 10,000 |
|---|---:|---:|---:|---:|---:|---:|
| Direct | 88.28 | 75.59 | 60.94 | 38.87 | 20.31 | 26.56 |
| Guided | 92.97 | 78.71 | 61.43 | 33.40 | 19.92 | 7.03 |
| Champion | 92.97 | 83.79 | 68.65 | 51.95 | 35.55 | 25.00 |

Direct scored 60.94% [56.88, 64.99] against UCT 300 without search. Champion at 100
simulations reached 51.95% against UCT 1,000, with a 95% interval of 46.24–57.67%. The fixed UCT 100 event cost Champion about 235 µs per turn and
UCT 214 µs. Direct needed about 29 µs. The assigned fit and the type of
opponent matter when comparing roles.

In head-to-head play Champion scored 56.05% against Guided and 58.59%
against Direct. Against early Zero and recursive persistence respectively,
Direct scored 84.38% and 61.52%, Guided 87.89% and 70.90%, and Champion
95.51% and 78.52%. Each comparison used 128 pairs.

## Audit

The [registration](PROTOCOL.md) at `0fe4f298` preceded scoring. The
[match archives](results/) contain 10,560 Connect Four and 13,376
Othello games, including 17,865 forced passes. All 68 event records
passed terminal replay and budget checks. Learn qualified 58 paired
contrasts. The uninstrumented executables matched 5,373 sampled
incumbent actions across fixed events. No engine, graph or model
was promoted. The [offline scorecard](Scorecard.html) runs from disk.
For source inspection see the [runner](events.py), [reviewer](review.py)
and [independent referees](audit.rs).

## Scope and interpretation

Both ladders report percentages with 128, 512, 256, 128, 64 and 32
opening pairs from left to right. The shorter high-budget panels have
wide uncertainty. Treat sparse scores near zero as descriptive. Normal
intervals can run past the valid range. The [offline scorecard](Scorecard.html)
clips those endpoints and includes all internal and historical matches.
The same starts recur across events. Do not pool their game totals as
independent observations. Direct is search-free and the other maintained
roles use 100 simulations except on the explicit clocks. No result measures
the effect of fresh training through Learn. That comparison waits for
Foundation 2 and a new sealed qualification.
