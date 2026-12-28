# Zero Arena • Frozen Connect Four tournament

**The strongest player depends on what the opponent can spend.** Reflected repair led the search-free field. Reflected consolidation won the round robin. The reflected combination of the repaired policy and a consolidated evaluation led against MCTS 100. Under a 1 ms clock, the original consolidated player narrowly led its reflection.

[Open the Arena guide](../../arena/README.md) · [Full standings](../../arena/Players/tournament.json) · [Reproduce](../../scripts/tournament.sh)

## What to play

| Use | Frozen player | Score | Sample |
|---|---|---:|---|
| No search | Reflected repair, seed 3 (`pooled-3`) | 61.65% | All four-move sequences vs MCTS 100 |
| Guided against MCTS 100 | Reflected combination (`joint-mirror`) | 86.80% | All four-move sequences |
| Against the other finalists | Reflected consolidation (`mirror-ema`) | 67.52% | 1,084 wins, 252 draws, 456 losses |
| Equal 1 ms CPU allowance vs MCTS | Consolidated, window 6, seed 101 (`ema-6-101`) | 60.81% | 226 wins, 15 draws, 143 losses |

Each score counts a win as one and a draw as half. These are point estimates for the tested fields. The round-robin leader scored 56 wins, 23 draws and 49 losses against the reflected combination. The two best equal-clock scores were 60.81% and 60.42%. Neither gap establishes a unique champion.

### Opponent ladder

These columns keep the same players throughout. Guided uses 100 simulations per turn except in the clock row. Each cell covers 384 games.

| Opponent | Direct reflected repair | Guided reflected combination | Guided reflected consolidation |
|---|---:|---:|---:|
| Random | 98.96% | 100.00% | 100.00% |
| MCTS 30 | 84.11% | 96.74% | 96.09% |
| MCTS 100 | 64.71% | 88.28% | 84.51% |
| MCTS 300 | 41.41% | 72.92% | 75.13% |
| MCTS 1,000 | 30.08% | 57.81% | 57.03% |
| MCTS 3,000 | 24.48% | 46.88% | 44.40% |
| MCTS 10,000 | 22.14% | 38.41% | 39.71% |
| Alpha-beta depth 6 | 30.47% | 51.43% | 52.34% |
| Perfect, ply 28 | 31.90% | 44.92% | 44.27% |
| MCTS, 1 ms each | 32.81% | 57.81% | 60.42% |

**Equal simulations can mean very different costs.** In the MCTS 100 row the reflected combination took 862 µs per decision against 68 µs for conventional search. At 1,000 opponent simulations it took 805 µs against 673 µs. At 3,000 the estimated 95% interval for its score spans 42.1–51.7%. Its performance against these opponents cannot establish a human rating.

Direct took 5.29 µs against MCTS 100. Giving both sides 1 ms lets MCTS spend virtually all its clock while Direct still evaluates once. A second comparison calibrated MCTS to Direct's mean decision time on the qualifier. The reflected repair scored 97.14% there, consuming 5.55 µs against 6.90 µs. At this scale the two-simulation minimum and timer overhead matter. This is a weak opponent.

### What reflection changed

All 2,401 four-move sequences, two colours and three new random streams gave 14,406 games per finalist. The same repaired policy scored 55.46% alone and 61.65% after reflection, a paired gain of 6.19 percentage points (approximate margin ±0.89). The latter scored 61.90%, 62.02% and 61.04% separately. Fixed orientation on the five-specialist bank for history 3 scored 59.95%. The best individual history and the earlier six-history mean answer different questions.

Within the 30 Arena value checkpoints, seed 2 at generation 10 led qualification with 84.11% and scored 81.30% on the full sequence set. The other 29 played only the qualifier. The round-robin winner, reflected consolidation, scored 85.04% on all sequences.

The reflected combination scored 86.80% against 83.36% for the original consolidated player (+3.44 ±0.68 points). This comparison changes both the policy and the representation. Enabling proof propagation on the combination scored 86.56%. These trials reuse trained checkpoints and vary opponent randomness. They do not replicate training.

## Field and protocol

The [qualifier](screen.txt) contains 66 players. Thirty are Arena generations 1–10 for seeds 1–3. Three are Arena's final guided models. Nine are early, repaired and reflected repaired policies from [retention](../retention/README.md). Twelve use the [shared scores and fixed frame](../equivalence/README.md) on six frozen banks. Six are [consolidated](players/) checkpoints. The last six test combinations. The raw results identify each entry by its exact file key.

- `early-3` uses generation 5. `confirmed-3` uses the generation 15 replay refit. `pooled-3` gives each template and its reflection half its original weight. It evaluates the current legal moves directly. Equal scores keep the first legal move.
- `ema-W-S` starts from generation 25 of history S, replay window W, then applies a 2% moving average to each generation through 100. The six exported models came from working copies of the full histories. The export stage reads `long-{101,102,103}.sqlite` for window 6 and `control-{101,102,103}.sqlite` for window 3. It checks generation and text round trip. Normal reproduction reads the frozen models only.
- `ema-direct` takes the policy alone from `ema-6-101`. `mirror-ema` reflects both its value and policy. `joint` combines that original value with the repaired seed 3 prior. `joint-mirror` reflects both components. `joint-prove` also propagates proofs within MCTS. `joint-fast` uses a single leaf evaluation instead of evaluating replies. Reflection materialises transformed copies of existing terms with no weight fitting.
- Thirteen reference and combination entries were fixed in the harness. The best Arena value, Arena policy, consolidated, Direct and Guided qualifiers also advanced, skipping duplicates. Ties for advancement take the last in roster order. Fifteen finalists resulted. The field samples the archives and leaves other configurations untested.

The [opening list](openings.txt) comes from shuffling four-move sequences with seed 244000, retaining the first occurrence per board or reflection and skipping self-reflections. All games start with empty controller memory. Each side carries its own controller through the game. Both colours play every opening. Each match uses separate random streams for the two sides, keyed by opening index and colour, shared across configurations.

| Stage | Population | Games |
|---|---|---:|
| [Qualifier](screen.txt) | 96 opening pairs, MCTS 100, seed 244001 | 12,672 |
| [Ladder](ladder.txt) | Next 192 pairs, seven opponents, seed 244002 | 40,320 |
| [Rivals](rivals.txt) | Same 192 pairs, alpha-beta and 1 ms, plus six Direct calibrations | 13,824 |
| [Perfect](perfect.txt) | Separate 192 endgames, seeds 244003–4 | 5,760 |
| [Round robin](league.txt) | Next 64 opening pairs, 105 pairings, seed 244005 | 13,440 |
| [All sequences](confirm.txt) and [remaining finalists](remaining.txt) | Shuffle 244006, streams 244007–9 | 216,090 |
| Total | Excludes calibration warmups, move probes and reruns | 302,106 |

The all-sequence check includes transpositions, reflected boards and openings seen earlier. It restores the earlier sequence weighting. It was added after seeing initial results and extended to the full field after the league. Only the three small opening panels are mutually disjoint within this tournament. None is claimed to be unseen throughout Zero's entire research history.

The CPU clock uses per-thread processor time. Both searchers complete at least two simulations, then check the deadline between simulations. Proof search can finish early. Zero and MCTS used about 1,009 and 1,022 µs per turn respectively in the leading equal-clock match. OS scheduling, cache state, concurrent work and machine speed affect these results. Clocks and timings will vary on replay.

## Independent examination

The standalone opponent uses a seven-bit column layout, centre-first alpha-beta and counts open lines at its depth-six horizon. It shares neither Zero's weights nor its search implementation. This is an in-repository comparison engine. Its strength against external tournament engines is unknown.

For the [endgames](endgames.txt), random legal nonterminal moves led to ply 28. The sample excludes immediate wins, single choices and mirrored duplicates. It contains 64 wins, 64 draws and 64 losses for the first mover. Zero's solver and the separate column engine searched to terminal and had to agree on the outcome of every root option and every option considered on the perfect opponent's turns. The opponent preserves the best outcome and takes the lowest column on ties. Zero sees no answers. Every paired result is checked against both exact colour bounds. Perfect play on both sides would score 50%.

The [first-move test](accuracy.txt) separates 119 positions with a consequential choice from 73 where every legal choice has the same result. The reflected repair kept the optimal outcome on 87/119, the reflected combination on 114/119. A correct first move can still lead to a later mistake. These endgame scores do not measure play against a solver from move one or prove a win against every defence.

## Audit and reproduction

Run from the repository root.

```sh
python3 scripts/tournament-audit.py
scripts/tournament.sh work/my-new-cup 8
```

The [hash manifest](freeze.sha256) records the input files, implementation and evidence for this run. The first command audits the archived rows and compares the generated standings with the app. The second creates a new directory and checks every fixed-work game pair against the archive. It needs the models in the repository. It never trains a player or opens a learning database. To generate an alternative app data file use the audit script with a result directory and `--write PATH`.

Each pair digit is three times the player's half-points as first mover plus its half-points as second mover (0, 1 or 2). The other player's league score is the complement. CPU columns are totals in microseconds, divided by decision counts for display. Move strings are one-based. Mask bit zero denotes column one.

Arena groups the two colours by opening and averages all opponents or repeated streams for that opening within the event. The displayed interval is the mean ±1.96 sample standard errors across those groups, clipped to 0–100%. Differences use paired opening scores. These are descriptive normal approximations. They can collapse at the extremes, ignore model selection and related boards, and do not estimate training-seed uncertainty. On the exhaustive panel the spread describes variation across sequences.
