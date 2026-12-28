# Knotrail Zero: first results

**Corrected on 27 December, 17:00 GMT.** Two findings about Knotrail in the first version blamed the engine for what this project did: how much it examines, and why a second save of a search took ten times as long. See [ZERO-PERF](#zero-perf-what-the-engine-costs-and-what-this-project-got-wrong). The learning and playing results are not affected. The first version is commit `408b80c`.

**Added later on 27 December.** A learned move policy (ZERO-009), and matches at equal processor time (ZERO-011), where the learned player is now slightly ahead. The summary below is that of the first run and is left as it was.

27 December 2026, one autonomous run of two hours (14:54 to 16:54 GMT). Everything here was built and measured in that run, on a machine that was doing much other work (load average 120 to 190 on 16 cores).

## Summary

**The loop works. The headline result does not hold yet.**

The question was whether the learning loop of AlphaGo Zero can be built without a neural network: self-play, tree search, a learned evaluation, and qualification of every revision. It can, on tic-tac-toe and Connect Four, with one learner that knows neither game.

The result that would have been convincing was a learned graph that matches pure search with ten times less search, the cost of the graph included. Measured on Connect Four over three training seeds:

| Question | Answer |
|---|---|
| Does the learned graph help search at equal simulations? | **Yes.** 0.807, 0.667 and 0.608 of the points against pure playouts at 100, 300 and 1,000 simulations each (±0.05, 300 games each) |
| Equal strength with 10 times fewer simulations? | **Not quite.** 0.428, 0.435 and 0.458 (±0.055). Equal strength is at about 5 times fewer |
| Equal strength with 10 times less processor time? | **No.** One learned simulation costs as much as 7 to 9 playout simulations, so at equal processor time the two are about level |
| Does the learned graph play without search? | **No.** 0.033 of the points against playouts with 300 simulations |
| Does it keep improving with experience? | **Weakly.** Most of the gain comes with the first accepted generation |
| Is the learned computation inspectable and revisable in Knotrail? | **Yes.** Every accepted generation is a published revision, rejected ones are private trials, a term can be removed and restored, and Knotrail's own execution of the graph equals the fast evaluator bit for bit |
| Can Knotrail run the graph inside the search? | **No.** A session takes 16 to 36 ms per Connect Four position, the compiled evaluator 2.6 to 4.8 µs |

So experience made search narrower, and it did not make reasoning cheaper. A diagnostic on tic-tac-toe (ZERO-005) says that the first limit there is what self-play teaches, and mostly which positions it visits, not the form of the learned graph.

## What was built

A separate repository, `knotrail-zero`, that uses the released Knotrail v0.8.0 from outside. About 3,700 lines of Rust and 14 tests. Nothing in the Knotrail repository was changed.

| Part | What it is |
|---|---|
| Games | One implementation of "k in a row" on a board, with or without gravity. Tic-tac-toe and Connect Four are two settings of it. Checked against 5,478 positions and 255,168 games of tic-tac-toe, and the known counts of Connect Four positions to 8 moves |
| Search | Monte Carlo tree search. A leaf is valued by a random playout, by the learned value, or by the learned value after each move, which also orders the moves. Positions reached by different orders of moves can be shared |
| Learned evaluation | `tanh(bias + sum of weight × matches)`. A term is a template of up to 6 cells within a 4 by 4 window. Each cell accepts a set of contents: mine, theirs, empty, off the board. The template is tried at every place, and its matches are counted |
| Learner | Fits weights with Adam. Grows templates by a beam search that adds one cell at a time and scores a candidate by how much of the remaining error it would explain. A round of growth is kept only if the error on held-out games falls |
| Qualification | A candidate plays the holder. It replaces the holder unless it scores less than half the points |
| Ground truth | Tic-tac-toe is solved completely. Late Connect Four positions are solved by alpha-beta. The learner never sees either |
| Knotrail | The evaluation is an ordered2 graph of cells, matches, terms and an output. A search can be stored as a graph too |

**What "zero" means here.** The learner is given the rules, and for each cell whether it is mine, theirs, empty or off the board. It is given no line, no threat, no centre, no notion of gravity. Two things are built in and are not learned: a template is tried at every place on the board, and it fits in a 4 by 4 window. The same learner, with the same settings, ran on both games.

## ZERO-001: tic-tac-toe against its solution

There are 5,478 positions, and 4,520 of them are not finished. For the player to move 2,836 are won, 1,052 drawn and 632 lost. The start is a draw. A random move keeps the value of the position in 58.0% of them.

Pure search with playouts, judged at every one of the 4,520 positions:

| simulations | shared | moves that keep the value | positions stored, mean | playout moves, mean | ms per position |
|---:|---|---:|---:|---:|---:|
| 25 | tree | 4301 of 4520 (0.9515) | 12.6 | 21 | 0.007 |
| 25 | graph | 4301 of 4520 (0.9515) | 12.5 | 21 | 0.007 |
| 100 | tree | 4461 of 4520 (0.9869) | 25.4 | 39 | 0.018 |
| 100 | graph | 4456 of 4520 (0.9858) | 23.7 | 37 | 0.016 |
| 400 | tree | 4510 of 4520 (0.9978) | 42.2 | 61 | 0.053 |
| 400 | graph | 4513 of 4520 (0.9985) | 34.3 | 51 | 0.053 |
| 1600 | tree | 4520 of 4520 (1.0000) | 59.6 | 83 | 0.187 |
| 1600 | graph | 4520 of 4520 (1.0000) | 40.4 | 59 | 0.186 |
| 6400 | tree | 4520 of 4520 (1.0000) | 73.2 | 97 | 0.714 |
| 6400 | graph | 4520 of 4520 (1.0000) | 42.5 | 61 | 0.710 |

- **Sharing positions does not change how well the search plays.** It stores 42% fewer positions at 6,400 simulations and takes the same time.
- **From 1,600 simulations on, every move is right.**

**A search can stop and go on.** A search of Connect Four ran 10,000 simulations, was stored in a Knotrail repository, and was loaded by a second process that ran 10,000 more. The result equals an uninterrupted search of 20,000 in every position, count and sum (fingerprint `378756d20e6fcf3b` for both). A test holds this in memory for both games, shared or not.

**Storing it is expensive.** The search itself took 0.02 s. Storing 9,906 positions took 0.8 s and 18 MB. Storing the 19,764 positions of the continued search as a second commit took 7.8 s and brought the file to 53 MB. Most of those 7.8 s came from how this project opened the store, see ZERO-PERF-003.

## ZERO-002: learning tic-tac-toe by self-play

Five seeds, 8 generations of 600 games, 50 simulations a move. Generation 0 plays with random playouts only. Share of the 4,520 positions in which the move keeps the value:

| Seed | Learned graph, no search, generation 1 | Generation 8 | Learned graph with 50 simulations, generation 8 | Value in the right class (won, drawn, lost) |
|---:|---:|---:|---:|---:|
| 1 | 0.872 | 0.905 | 0.989 | 0.659 |
| 2 | 0.860 | 0.892 | 0.987 | 0.583 |
| 3 | 0.861 | 0.916 | 0.988 | 0.713 |
| 4 | 0.872 | 0.960 | 0.994 | 0.814 |
| 5 | 0.861 | 0.926 | 0.986 | 0.718 |
| Random move | 0.580 | | | |
| Playouts, 50 simulations | | | 0.971 | |

- **Without any search the learned graph picks a right move in 89 to 96% of all positions.** A random move does in 58%.
- **With search it is better than playouts at the same budget in every seed,** 98.6 to 99.4% against 97.1%.
- **It never reaches 100%, and the search result does not improve after generation 1.** Later generations improve only the player without search.

## ZERO-003: what it found, and what happens without it

**Some discoveries are readable.** In the first Connect Four generation of seed 1 the learner found a row of four cells that are mine or empty with one of them mine, weight +0.126, and the same for the opponent, weight −0.148: a four that is still open. Each has two more cells around it. The heaviest term of seed 2, weight +1.07, is `emmM` on the bottom row: empty, mine, mine, then mine or empty. On tic-tac-toe an early run found "mine, empty, mine" and "empty, mine, mine" in a line, which is a win in one.

**Most are not.** A typical term mixes sets such as "theirs or off the board" over six cells. The learned models are lists of 60 to 134 such terms. They can be inspected, but I would not call them understood. The lists are in `results/*-model.txt`, and the README says how to read them.

Removing one term and playing the result against the whole model, 300 simulations each, 80 games each, Connect Four:

| Seed | Largest loss from one term | Other single terms | First accepted generation removed |
|---:|---:|---|---:|
| 1 | 0.344 ±0.096 | 0.350 to 0.606 | 0.275 ±0.093 |
| 2 | 0.113 ±0.065 | 0.212 to 0.550 | 0.113 ±0.067 |
| 3 | 0.269 ±0.092 | 0.338 to 0.575 | 0.450 ±0.106 |

- **Single discoveries carry real weight.** Without one term of seed 2 the player scores 0.113 against itself.
- **Some terms may hurt.** Removing the heaviest term of seed 1 gave 0.606 ±0.099. That is one match and needs repeating before anything is concluded.
- On tic-tac-toe, removing the term that matters most takes the player to 0.441 ±0.063 over 144 games from all 72 openings.
- Weights were not fitted again after a removal, so this measures the term in the model as it stands.

## ZERO-004: Connect Four

Three seeds, 10 generations of 2,000 games, 300 simulations a move, about 60,000 positions a generation. 6, 7 and 6 of the 10 candidates were accepted. The models have 60, 134 and 100 terms. Training took 5 to 9 minutes each on 5 threads.

### Against two fixed opponents

Points out of 1, with a 95% interval and the number of games. The learned rows pool the three seeds. "learned N" searches with the learned value of every move from a leaf. "learned leaf" values only the leaf. "learned with playouts" averages the learned value with one playout.

| player | against playouts 300 | against playouts 3000 | ms per move |
|---|---:|---:|---:|
| random | 0.000 ±0.000 (100) | 0.000 ±0.000 (100) | 0.000 |
| playouts 30 | 0.015 ±0.022 (100) | 0.030 ±0.033 (100) | 0.022 |
| playouts 100 | 0.250 ±0.084 (100) | 0.065 ±0.047 (100) | 0.063 |
| playouts 300 | 0.480 ±0.093 (100) | 0.155 ±0.067 (100) | 0.178 |
| playouts 1000 | 0.785 ±0.079 (100) | 0.280 ±0.086 (100) | 0.600 |
| playouts 3000 | 0.735 ±0.085 (100) | 0.535 ±0.095 (100) | 1.883 |
| playouts 10000 | 0.855 ±0.068 (100) | 0.650 ±0.089 (100) | 6.868 |
| playouts 30000 | 0.905 ±0.055 (100) | 0.745 ±0.079 (100) | 23.232 |
| learned, no search | 0.033 ±0.020 (300) | 0.028 ±0.018 (300) | 0.014 |
| learned 10 | 0.465 ±0.055 (300) | 0.285 ±0.049 (300) | 0.064 |
| learned 30 | 0.543 ±0.055 (300) | 0.243 ±0.047 (300) | 0.174 |
| learned 100 | 0.573 ±0.055 (300) | 0.292 ±0.049 (300) | 0.515 |
| learned 300 | 0.678 ±0.052 (300) | 0.440 ±0.054 (300) | 1.392 |
| learned 1000 | 0.747 ±0.047 (300) | 0.475 ±0.055 (300) | 4.264 |
| learned 3000 | 0.830 ±0.041 (300) | 0.603 ±0.054 (300) | 11.810 |
| learned leaf 100 | 0.485 ±0.056 (300) | 0.318 ±0.051 (300) | 0.193 |
| learned leaf 300 | 0.548 ±0.054 (300) | 0.325 ±0.051 (300) | 0.550 |
| learned leaf 1000 | 0.625 ±0.054 (300) | 0.297 ±0.050 (300) | 1.771 |
| learned leaf 3000 | 0.693 ±0.051 (300) | 0.442 ±0.055 (300) | 5.087 |
| learned with playouts 30 | 0.452 ±0.055 (300) | 0.160 ±0.040 (300) | 0.180 |
| learned with playouts 100 | 0.613 ±0.054 (300) | 0.282 ±0.050 (300) | 0.532 |
| learned with playouts 300 | 0.700 ±0.051 (300) | 0.412 ±0.053 (300) | 1.463 |
| learned with playouts 1000 | 0.818 ±0.042 (300) | 0.492 ±0.055 (300) | 4.543 |
| learned with playouts 3000 | 0.860 ±0.038 (300) | 0.713 ±0.050 (300) | 12.502 |
| learned with playouts 10000 | 0.910 ±0.031 (300) | 0.788 ±0.045 (300) | 37.542 |

The time column comes from separate matches on a loaded machine, so use the next table for costs.

### Head to head, with the cost of both sides

Both players are timed in the same games on the same threads. 300 games a row, all three seeds.

| learned | playouts | times the simulations | points of the learned player | per seed | learned ms per move | playouts ms per move | times the processor time |
|---|---|---:|---:|---|---:|---:|---:|
| learned 100 | playouts 100 | 1 | 0.807 ±0.043 (300) | 0.71, 0.88, 0.83 | 0.530 | 0.060 | 0.11 |
| learned 100 | playouts 300 | 3 | 0.593 ±0.054 (300) | 0.57, 0.65, 0.56 | 0.511 | 0.172 | 0.34 |
| learned 100 | playouts 1000 | 10 | 0.428 ±0.055 (300) | 0.43, 0.48, 0.37 | 0.504 | 0.572 | 1.13 |
| learned 100 | playouts 3000 | 30 | 0.342 ±0.052 (300) | 0.32, 0.37, 0.34 | 0.515 | 1.828 | 3.55 |
| learned 300 | playouts 300 | 1 | 0.667 ±0.051 (300) | 0.66, 0.73, 0.61 | 1.400 | 0.172 | 0.12 |
| learned 300 | playouts 900 | 3 | 0.555 ±0.055 (300) | 0.56, 0.59, 0.52 | 1.382 | 0.515 | 0.37 |
| learned 300 | playouts 3000 | 10 | 0.435 ±0.054 (300) | 0.41, 0.47, 0.42 | 1.394 | 1.828 | 1.31 |
| learned 300 | playouts 9000 | 30 | 0.328 ±0.051 (300) | 0.32, 0.40, 0.28 | 1.428 | 5.935 | 4.16 |
| learned 1000 | playouts 1000 | 1 | 0.608 ±0.054 (300) | 0.56, 0.69, 0.58 | 4.191 | 0.575 | 0.14 |
| learned 1000 | playouts 3000 | 3 | 0.557 ±0.055 (300) | 0.54, 0.56, 0.58 | 4.182 | 1.841 | 0.44 |
| learned 1000 | playouts 10000 | 10 | 0.458 ±0.055 (300) | 0.42, 0.48, 0.47 | 4.265 | 6.651 | 1.56 |
| learned 1000 | playouts 30000 | 30 | 0.333 ±0.051 (300) | 0.30, 0.36, 0.34 | 4.232 | 22.034 | 5.21 |
| learned with playouts 100 | playouts 100 | 1 | 0.823 ±0.042 (300) | 0.81, 0.83, 0.82 | 0.541 | 0.058 | 0.11 |
| learned with playouts 100 | playouts 300 | 3 | 0.565 ±0.055 (300) | 0.57, 0.58, 0.54 | 0.514 | 0.169 | 0.33 |
| learned with playouts 100 | playouts 1000 | 10 | 0.400 ±0.053 (300) | 0.41, 0.41, 0.39 | 0.521 | 0.575 | 1.10 |
| learned with playouts 100 | playouts 3000 | 30 | 0.295 ±0.050 (300) | 0.28, 0.28, 0.33 | 0.541 | 1.826 | 3.38 |
| learned with playouts 300 | playouts 300 | 1 | 0.703 ±0.051 (300) | 0.67, 0.74, 0.69 | 1.477 | 0.172 | 0.12 |
| learned with playouts 300 | playouts 900 | 3 | 0.558 ±0.054 (300) | 0.54, 0.60, 0.54 | 1.418 | 0.513 | 0.36 |
| learned with playouts 300 | playouts 3000 | 10 | 0.407 ±0.054 (300) | 0.40, 0.46, 0.37 | 1.446 | 1.811 | 1.25 |
| learned with playouts 300 | playouts 9000 | 30 | 0.302 ±0.050 (300) | 0.28, 0.35, 0.27 | 1.485 | 5.868 | 3.95 |
| learned with playouts 1000 | playouts 1000 | 1 | 0.635 ±0.053 (300) | 0.66, 0.66, 0.58 | 4.366 | 0.575 | 0.13 |
| learned with playouts 1000 | playouts 3000 | 3 | 0.582 ±0.054 (300) | 0.57, 0.59, 0.58 | 4.344 | 1.817 | 0.42 |
| learned with playouts 1000 | playouts 10000 | 10 | 0.463 ±0.055 (300) | 0.41, 0.51, 0.47 | 4.421 | 6.616 | 1.50 |
| learned with playouts 1000 | playouts 30000 | 30 | 0.305 ±0.049 (300) | 0.29, 0.37, 0.25 | 4.444 | 22.365 | 5.03 |

- **At equal simulations the learned player wins,** in all nine seed and budget combinations.
- **At 10 times fewer simulations it is a little behind,** 0.43 to 0.46. Two of the three intervals exclude 0.5.
- **In processor time there is no gain.** Where playouts get 3 times the simulations they use about 0.4 of the learned player's time and lose. Where they get 10 times they use 1.1 to 1.6 times the time and win. The crossing is near equal time.
- **Adding a playout to the learned value changes little head to head.** At large budgets it has the highest scores in the table above, 0.713 and 0.788 against playouts 3,000, and also the highest cost.
- At the very smallest budget the learned graph is ahead for its cost: with 10 simulations (0.06 ms a move) it scores 0.465 and 0.285, where playouts at the same cost (100 simulations) score 0.250 and 0.065. That advantage is gone by 0.5 ms a move.

### Against exact play

312 positions from 14 to 29 moves into a game were solved exactly, with every move from them. Share of positions in which a player's move keeps the value:

| Player | Seed 1 | Seed 2 | Seed 3 |
|---|---:|---:|---:|
| Random | 0.699 | | |
| Learned, no search | 0.824 | 0.827 | 0.805 |
| Playouts 100 | 0.904 | | |
| Playouts 1,000 | 0.942 | | |
| Playouts 10,000 | 0.974 | | |
| Learned 30 | 0.942 | 0.936 | 0.926 |
| Learned 300 | 0.946 | 0.962 | 0.946 |
| Learned 1,000 | 0.949 | 0.958 | 0.962 |
| Learned with playouts 10,000 | 0.974 | 0.978 | 0.974 |

- **30 learned simulations do about what 1,000 playout simulations do.**
- **Then it levels off.** 1,000 learned simulations are no match for 10,000 playouts. A search that trusts a biased value cannot search its way out of the bias.
- The learned value alone names the winning side in 71 to 73% of the 288 decided positions. Always naming the commoner side gives 60%.

### A frozen learner against one that goes on

Each generation against generation 1 of its own seed, frozen, 80 games:

| Seed | Generation 3 | Generation 6 | Generation 10 | Generation 10 against playouts with 10 times the simulations |
|---:|---:|---:|---:|---:|
| 1 | 0.544 | 0.556 | 0.700 ±0.097 | 0.312 (generation 1: 0.362) |
| 3 | 0.588 | 0.613 | 0.613 ±0.102 | 0.381 (generation 1: 0.250) |

In seed 2 the first candidate was rejected, so its generation 1 is the empty model, and later generations score 0.67 to 0.91 against it. Against playouts with 10 times the simulations seed 2 goes from 0.175 at generation 2 to between 0.37 and 0.49 from generation 6 on.

**Going on helps, but weakly and unevenly.** Seed 1 beats its frozen self clearly only at generation 10 and gains nothing against playouts.

### A cheaper graph in place of the learned one

One attempt at substitution: remove the terms that are missed least for the tests they cost, fit again, and qualify against the whole model. **It found nothing.** With the held-out error allowed to rise by 2%, 59 of the 60 terms of seed 1 stayed, and that model scored 0.427 ±0.066 against the whole one. This simple pruning finds no slack.

## ZERO-005: is it the form or the teaching?

A diagnostic outside the loop. The same learner was given the exact value of 4,068 tic-tac-toe positions (452 more were held out) in place of self-play, and revised 16 times.

| Teacher | Terms | No search, moves that keep the value | Value in the right class | With 50 simulations |
|---|---:|---:|---:|---:|
| Self-play, 8 generations, 5 seeds | 72 to 139 | 0.892 to 0.960 | 0.583 to 0.814 | 0.986 to 0.994 |
| Self-play, 24 generations, 3 seeds | | 0.927 to 0.931 | 0.742 to 0.754 | 0.987 to 0.990 |
| Self-play with 400 simulations a move, 3 seeds | | 0.913 to 0.925 | 0.696 to 0.716 | |
| Self-play with values proved by the search, 5 seeds | 44 to 160 | 0.910 to 0.945 | 0.694 to 0.749 | 0.979 to 0.988 |
| Self-play, a random move 3 times as often (0.3), 5 seeds | | 0.903 to 0.948 | 0.681 to 0.770 | 0.988 to 0.997 |
| Self-play, a random move 6 times as often (0.6), 5 seeds | | 0.923 to 0.949 | 0.688 to 0.746 | 0.993 to 0.997 |
| Exact values, only for positions self-play visits | 337 | 0.958 | 0.814 | 0.993 |
| Exact values of all positions | 198 | 0.987 | 0.889 | 1.000 |

- **The form can hold much more than self-play put into it.** With exact values the same kind of graph plays every one of the 4,520 positions right with 50 simulations, and 98.7% with none.
- **More search for the targets, or three times the experience, closes little of the gap.**
- **Which positions are visited matters more than how exact the targets are.** Self-play from playouts visits 2,874 of the 4,520 positions. With exact values for those only, the player with search stays at 99.3%, where self-play already is. Without search it reaches 95.8%, which is about half of the way from self-play to the ceiling.
- **Wider self-play helps, as that predicts.** With a random move in 30% of turns, where it was 10%, the mean with search goes from 0.989 to 0.993, and to 0.995 at 60%. Without search it goes from 0.920 to 0.937 and 0.936. Nine of the ten runs beat the mean of the five before. The rates 0.3 and 0.6 were the only two tried, and were tried after seeing the diagnosis. The measure counts all positions equally, which favours a player that has seen odd ones.
- **Proved values did not help.** The search can prove a position won, drawn or lost from its moves, and the learner then gets that value in place of a game's result. Mean without search 0.923 against 0.920, and with search 0.984 against 0.989. A test holds every proved value of tic-tac-toe to the solution. This is off by default, and a stored search does not carry proofs.
- The rates with exact values are mostly on positions that were learned from, so they measure what the form can represent, not what it generalises to. The held-out error was 0.107 against 0.062.
- **On Connect Four the same change did nothing in one run.** Seed 1 with a random move in 15% of turns, where it was 3%: 0.645, 0.370 and 0.420 against playouts with 1, 10 and 10 times the simulations at 300, 300 and 1,000 (±0.09), where the seed had 0.66, 0.41 and 0.42. One seed and one rate, so it shows no gain and rules little out.
- **The ceiling was not measured for Connect Four,** where no complete solution is at hand.

## Knotrail as the substrate

| | Tic-tac-toe, seed 1 | Connect Four, seeds 1 to 3 |
|---|---:|---:|
| Accepted generations, each a published commit | 6 | 6, 7, 6 |
| Rejected candidates, each a private commit that was run and never published | 2 | 4, 3, 4 |
| Model read back from a reopened file equals the learner's | yes | yes |
| Positions at which Knotrail's execution equals the compiled evaluator bit for bit | 773 of 773 | 428 of 428 each |
| Occurrences in the graph | 437 | 1,701 to 3,508 |
| Examined per position | 389 | 1,305 to 2,773 |
| Ran per position | 72 | 166 to 368 |
| Time per position, Knotrail session | 3.9 ms | 16 to 36 ms |
| Time per position, compiled | 1.6 µs | 2.6 to 4.8 µs |
| Remove the heaviest term, then restore it with `revert` | equal to before | equal to before |

**What this shows.** The learned computation is a versioned, executable object. Its history says which generation was accepted against what score. A candidate can be tried without being published. The graph is the definition, and a fast evaluator compiled from it is held to the same bits.

**What it does not show.** Knotrail does not run the evaluation inside the search. A session is four orders of magnitude slower than the compiled form. The incremental look-ahead that made the search cheaper (only the tests that look at the changed cell run again, same bits, about 1.8 times faster on a trial model) is written by hand in the evaluator.

### Findings for the engine

1. **Withdrawn: "77 to 89% of all occurrences are examined, though one stone changed".** The graph sees the board from the player to move, so every stone changes sides at every move. On average 13.7 cells change, not one, and nearly all that was examined had to be. See ZERO-PERF-001. What is slow is each examined operation.
2. **A search stored as a graph costs about 1.8 KB a position.** Saving again wrote about as much as the whole search does in a new file.
3. **`revert` works only directly after the commit it undoes** in this shape, because every install declares the output again.
4. **Notes are not keyed by commit,** so the commit is written into the text of the note.
5. **Floats must be finite,** so other values are stored as their bits.

## Knotrail under this workload

A note that arrived during the run lists where Knotrail Zero should press on the engine. This is what the run measured for each, and what it did not. Game rules, the search and the learner are all outside Knotrail, and the search here is the conventional Rust implementation to compare against.

| Capability | What this run did | What it found |
|---|---|---|
| Incremental execution | One session tick per position, all cells observed | Close to the least possible work: 1,043 operations examined where 1,015 had a changed input (ZERO-PERF-001) |
| Speculative execution, millions of futures | Not in Knotrail. The search holds its tree in memory | In memory: about 0.6 µs a playout simulation, 2.6 to 4.8 µs a learned evaluation. A session: 16 to 36 ms a position. With `probe` and one changed cell 1.2 to 2.8 ms a move, taken back exactly (ZERO-PERF-002) |
| Transposition handling | In the search, by the position itself | 42% fewer positions stored on tic-tac-toe, same play. Knotrail took no part |
| Historical revisions | One published commit per accepted generation, a private one per rejected candidate | Works. 10 generations of a 134-term model are 3.6 MB |
| Checkpointing | A search stored as a graph and continued in a second process | Exact. 1.8 KB a position, 0.8 s for 9,906 positions, and 7.8 s and three times the file for the next 9,858. Measured again: 2.9 s, and 0.7 s with `Verify::Now` (ZERO-PERF-003) |
| Ephemeral against durable | The split was made by hand: search in memory, learned model in Knotrail | The engine has no cheap place for short-lived state that I found |
| Computational substitution | A cheaper model in place of the learned one, qualified by play | Negative result. Knotrail's own substitution was not used |
| Determinism | Every run repeats for its seed. Knotrail's execution equals the compiled evaluator bit for bit | Held at 2,057 positions over four models |
| Concurrency | Threads in the harness only | Not tested in Knotrail |
| Compaction and discarded branches | Not tested | The file growth on the second save of a search says it will matter |
| Resource budgets | Simulations counted by the search. `spent()` read for the tables | Not tested as a limit |

**The cost of the graph abstraction, stated once:** as the definition and the history of a learned evaluation it costs megabytes and milliseconds, and it is worth that. As the thing a search runs or lives in, it is about 10,000 times slower than the compiled form today. My judgment is that a search could bear about 10 times.

**The first thing I would ask of the engine** is a cheaper examined operation. See the next section. Nothing here needs game knowledge in the core.

## ZERO-PERF: what the engine costs, and what this project got wrong

Three benchmarks for the engine, in `src/bin/perf.rs`. `scripts/perf.sh NAME [CHECKOUT]` runs them on the released Knotrail or on any checkout. Each compares every value with the compiled evaluator bit for bit, and stops at a difference. The outputs are `results/perf-*.txt`.

Counts are exact. Instructions repeat to about 1%. **Times vary by up to a factor of two on this machine**, so compare instructions, not times.

### ZERO-PERF-001: a full state observed, few changes

"Least work" is counted in plain Rust, without Knotrail: cells that changed, and operations with an input whose value changed. Model of seed 1, 1,701 occurrences, v0.8.0:

| How the session is used | Cells changed | Least work | Examined | Ran | Thousand instructions |
|---|---:|---:|---:|---:|---:|
| Board seen by the player to move, as in the runs above | 13.7 | 1,015 | 1,043 | 160 | 76,849 |
| Board seen by the first player, all cells observed | 1.8 | 222 | 263 | 55 | 20,539 |
| The same with provenance traced, which is the default | 1.8 | 222 | 1,700 | 55 | 161,848 |
| One tick, only changed cells corrected with `intervene` | 1.8 | 222 | 317 | 160 | 33,243 |
| The same on demand | 1.8 | 222 | 266 | 138 | 46,108 |

The 1.8 is above 1 because a new game clears the board.

- **Change propagation is close to the least possible.** Observing all 42 cells costs about 40 examined operations more than the least, which is the cells that did not change.
- **Seeing the board from one side costs a quarter.** That is a change to make in this project, not in the engine.
- **An examined operation costs about 78,000 instructions,** 7 to 15 µs here. That is where the time is.
- **Provenance is dear for this use.** Without `skip_provenance` every operation is examined.

**Where the instructions go,** from a profile of the second row on v0.8.0, inclusive and overlapping: finding the readers of a changed result 17%, writing each use out again to hash it 16%, reading rows 13%, decoding records 9%, SHA-256 itself about 4%. No part dominates.

**One change was tried.** The engine copies each use and encodes it again, to hash bytes that it already has. Hashing the fields directly gives the same causes. On `main` at `702758b` it takes 24 to 35% of the instructions away in every row and seed, and the 527 tests of the engine that ran pass. Those outputs are in commit `5b67dd4`. The engine took it up in its own form, see PR 136 below.

### ZERO-PERF-002: a move tried and taken back

Every legal move of a position in a `probe`, one changed cell each, then the move made for good. 537 moves tried:

| Ticks held before | Least work | Examined | Ran | Thousand instructions, v0.8.0 | `main` | `main` with the change |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 179.4 | 179.4 | 92.1 | 20,103 | 20,429 | 13,862 |
| 100 | 179.4 | 179.4 | 48.9 | 17,637 | 17,937 | 12,743 |
| 1,000 | 179.4 | 179.4 | 48.9 | 18,385 | 18,654 | 13,458 |

- **A probe examines exactly the least,** leaves the output as it was, and costs the same with 1,000 earlier ticks held.
- **It is still about 1,000 times slower** than evaluating the whole position with the compiled form: 1.2 to 2.8 ms against 1 to 2 µs. Finding less to examine cannot close that. At 179 operations, 40 µs a move leaves 0.2 µs for each.

### ZERO-PERF-003: saving a search that goes on

Three saves of 10,000 more simulations each, v0.8.0, processor time of the commit alone:

| Way | Save 1, 9,906 positions | Save 2, 19,764 | Save 3, 29,591 | File after 3, MB |
|---|---:|---:|---:|---:|
| `Verify::OnRead`, as in the runs above | 101 ms | 2,697 ms | 5,132 ms | 103.8 |
| `Verify::Now` | 104 ms | 417 ms | 774 ms | 103.8 |

- **Most of the jump was the verify mode that this project chose.** `OnRead` hashes a chunk each time it is read, and a commit after another one looks up every key it changes. `save_search` now uses `Verify::Now`.
- **Each save writes everything about twice.** A commit holds its edits as well as the chunks of the graph, and they are of like size:

| Save | Positions | New | Changed since the last save | Edits, MB | Chunks, MB | Directory, MB | The same graph alone, chunks, MB |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 9,906 | 9,906 | | 8.6 | 9.4 | 0.3 | 9.4 |
| 2 | 19,764 | 9,858 | 3,783 | 17.1 | 17.2 | 0.5 | 18.7 |
| 3 | 29,591 | 9,827 | 5,971 | 25.6 | 24.3 | 0.7 | 27.8 |

- **Chunks: a save writes as much as 87 to 92% of the whole graph,** and this includes the positions that are new. Taking off what the new ones add to the graph alone, 7.9 MB of the 9.4 MB that were there before are written again at save 2, and 15.1 of 18.7 MB at save 3. That is about 84 and 81%. Of the uses that were there before, 21 and 15% had changed. A visit changes every position on its way, and one change rewrites the chunk that holds it.
- **Edits: this project gives every position again,** changed or not. What goes away if it does not, with the same graph after each save (`perf sparse`):

| Given | Edits at save 2, MB | Edits at save 3, MB | Chunks at save 2 and 3, MB | Whole save 2 and 3, MB |
|---|---:|---:|---:|---:|
| Everything | 17.1 | 25.6 | 17.2, 24.3 | 34.8, 50.6 |
| Occurrences and rows that differ | 12.9 | 15.4 | 17.2, 24.3 | 30.6, 40.4 |
| The same, and in a kept row only the uses that differ | 10.5 | 11.2 | 17.2, 24.3 | 28.2, 36.2 |

So 19 and 28% of a later save is this project's doing, all of it in the edits. The chunks stay the same to the byte. `save_search` now gives only what differs, compared with the stored graph. A test makes three saves, checks each against the graph made from nothing, and lets the restored search go on: it is the same search.

### ZERO-PERF-004: both sides kept, and a plan prepared once

Two ideas on the same learned model, with nothing trained again. `src/plan.rs` is an experiment outside Knotrail.

- **Both sides kept.** The model sees the board from the player to move. One state is held for each player, so a move changes one cell in both. To judge a move that is only tried, one of them is enough: the one of the player who would be next.
- **A plan.** The graph of a commit is read once into dense arrays: operations in an order that puts inputs first, their uses, their readers, and declarations already decoded. A state is one number for each operation. It follows a change through the readers, stops where values stay the same, and takes back from a list.

Every legal move tried and taken back, 1,482 moves, thousand instructions a move, v0.8.0:

| | Seed 1 | Seed 2 | Seed 3 |
|---|---:|---:|---:|
| Operations examined, in Knotrail and in the plan alike, which is the least | 183.5 | 407.1 | 277.3 |
| Knotrail, a probe | 20,356 | 48,012 | 31,658 |
| Knotrail with PR 136 | 14,247 | 33,259 | 21,886 |
| The plan | 25.0 | 54.0 | 35.2 |
| Written by hand, as the search does it | 6.0 | 12.9 | 9.1 |
| One SHA-256 over the commit and all 42 cells | 2.5 | 2.4 | 2.5 |

- **Keeping both sides works and needs no training.** Seen by the player to move, a step takes 76.5 million instructions on seed 1. A move tried on the kept other side takes 20.4 million, with the same bits.
- **Moving on to the next position gains only 9 to 13% in Knotrail,** since both sides must follow, one correction at a time. In the plan it gains 58%.
- **The plan takes 1 part in 800 to 900 of the instructions of a probe.** Same graph, same operations examined, same bits. In the quietest run a move took 1.7, 6.7 and 3.8 µs, where the probe took 2.1, 6.8 and 3.5 ms. So the graph's structure is not what costs milliseconds.
- **Preparing took 2.5 to 7 ms** and 160 to 350 KB, once for each commit. A state takes 15 to 32 KB.
- **By hand it is still 4 times cheaper.** The search already uses that, so the plan does not make the player stronger at equal time.

**What the plan leaves out,** and a session does: causes and provenance, remembered and shared results, ticks and evidence, waiting, choice of inputs, budgets, refusals and saving. It also knows the five kinds of operation of this project, where Knotrail calls the consumer. So 800 is not a speed that Knotrail could have as it is.

**Naming could be done for a whole run.** A session names each result by a hash. One name for the commit and all inputs takes about 2,500 instructions, a tenth of the plan's run on seed 1. That leaves out hashing each cell's value. What would be given up is the cause of each operation inside. Whether that is acceptable is a question for the engine.

Every operation, not only the output, was compared with the Knotrail session at all 224 positions for both sides. At the 1,482 tried moves the output was compared.

### ZERO-PERF-005: explained afterwards

Can a prepared run be explained only when somebody asks? The plan ran 224 positions and left a receipt of each: the commit, the version of the operations, the 42 inputs, the output, and a name that covers all of it. Then each receipt was run again in a new session of Knotrail that was given nothing else, and compared operation by operation with a full session that had kept its provenance all along. v0.8.0:

| | Seed 1 | Seed 2 | Seed 3 |
|---|---:|---:|---:|
| Results of single operations compared | 381,024 | 785,792 | 550,816 |
| Same value, same cause and same provenance | all | all | all |
| Making a receipt with its name, thousand instructions | 8.2 | 8.3 | 8.2 |
| Explaining one run, thousand instructions | 204,147 | 447,779 | 321,167 |
| One input told wrongly: the output gives it away | 94.2% | 97.5% | 93.6% |
| The name gives it away | 100% | 100% | 100% |

- **Here nothing is lost by explaining later.** All 1.7 million causes and provenances are the very ones that the full session had.
- **An output that agrees does not prove the receipt.** In 3 to 6% of the cases a wrong input gave the same output. So a receipt has to name its inputs.
- **An explanation is dear,** 30 to 75 ms on this machine, because everything runs again. It pays if few runs are asked about.

**Why it works here, and may not elsewhere.** The operations are pure, there is one tick, no use reads an earlier one, all inputs are kept, and the commit is still there. A region that reads its own past needs that past, or a receipt for it. A commit that was compacted away cannot be explained. The name is a plain digest: it finds damage and mistakes, not somebody who alters a receipt and names it again. And a plan that computes something wrong is found only when its run is explained.

### ZERO-PERF-006: the baseline of our own evaluator

The engine's owner asks each consumer to qualify the engine on its normal work. For the search that is: score all legal moves of a position, none of them played, then play one. The positions were recorded before any run, with fixed seeds (`bench/positions-224.txt` and `bench/positions-2240.txt`, consecutive positions of random games). `scripts/baseline.sh` measures the evaluator on them as the search uses it. Every score was compared with the model's definition, bit for bit.

| Training run | Terms | Microseconds per move tried, 224 and 2,240 positions | Instructions, 224 and 2,240 | KiB of the compiled model |
|---:|---:|---:|---:|---:|
| 1 | 60 | 0.30, 0.27 | 2,994, 2,978 | 736, 688 |
| 2 | 134 | 0.58, 0.70 | 6,429, 6,408 | 1,472, 1,456 |
| 3 | 100 | 0.38, 0.46 | 4,343, 4,330 | 1,024, 928 |

The played moves are included. The machine was busy, so the instructions are the firmer figure. The engine has not been measured on this yet.

### PR 136 and `main`

- **PR 136 at `2778fe4`,** the engine's own form of the proposed change, against `main` at `702758b`: 24 to 33% fewer instructions in 001, 27 to 32% in 002. All counts and values are the same.
- **`main` at `702758b` against v0.8.0:** same counts, values and file sizes, 1 to 3% more instructions.

These three runs were made under a load of 20 to 107. Two of them ran at the same time.

## ZERO-009: a learned move policy

AlphaGo Zero's network gives a value and a policy. Until now the learner had only a value. The policy is a softmax over the moves, and the score of a move is the sum of the weights of the templates that fit with the move's cell as their origin. It is taught by how often the search visited each move: 4,000 games of self-play for each training run, 600 simulations a move, one game in ten held out. Terms are added one group at a time and kept only if held-out games confirm them (`src/policy.rs`, `src/teach.rs`).

| | Run 1 | Run 2 | Run 3 |
|---|---:|---:|---:|
| Terms | 248 | 184 | 216 |
| Names the first move of the search, held-out positions | 60% | 61% | 58% |
| Points against the same player without the policy, 100 simulations each | 0.545 | 0.590 | 0.602 |
| 300 simulations each | 0.567 | 0.530 | 0.578 |
| 1,000 simulations each | 0.568 | 0.483 | 0.538 |

300 games each, ±0.05.

- **It helps:** better in 8 of 9 matches, not at 1,000 simulations in run 2. Not every single one is beyond the margin.
- **It found threats by itself.** Among its terms are "three of theirs in a row with the gap at this cell" and the same for its own stones. Nobody gave it a line or a threat.
- **It does not replace the look at each move.** A player with value and policy that does not value every move first is cheaper and weaker (0.41 to 0.48).
- Here the policy was taught once, after the learning loop. ZERO-014 puts it into the loop.

## ZERO-011: equal processor time

**The learned player is now ahead of conventional search at equal processor time, by a little.** In the first run the two were about level.

First the search became cheaper, with every game the same as before. Each position keeps the counts of its templates for both sides, and a move only tests the placements that its cell can change. A move with 1,000 simulations went from 2.88 to 1.56 ms on run 1.

The match: the player with value and policy, with nothing tuned, against playouts that get as many simulations as fit in the same processor time (2.6 to 6.7 times as many). 800 games a cell, points of the learned player:

| Simulations | Opponent's exploration | Run 1 | Run 2 | Run 3 |
|---:|---:|---:|---:|---:|
| 100 | 1 | 0.591 ±0.033 | 0.594 ±0.033 | 0.537 ±0.034 |
| 100 | 1.4 | 0.597 ±0.033 | 0.557 ±0.034 | 0.522 ±0.034 |
| 300 | 1 | 0.570 ±0.033 | 0.529 ±0.033 | 0.501 ±0.034 |
| 300 | 1.4 | 0.600 ±0.033 | 0.526 ±0.034 | 0.535 ±0.034 |
| 1,000 | 1 | 0.568 ±0.033 | 0.551 ±0.034 | 0.527 ±0.034 |
| 1,000 | 1.4 | 0.608 ±0.033 | 0.545 ±0.033 | 0.535 ±0.034 |
| 3,000 | 1 | 0.584 ±0.033 | 0.528 ±0.033 | 0.528 ±0.034 |
| 3,000 | 1.4 | 0.620 ±0.033 | 0.569 ±0.033 | 0.546 ±0.034 |

- **Ahead in all 24, beyond the margin in 17.** The mean is 0.592, 0.550 and 0.529. In run 3 several margins only just clear one half.
- **How the opponent is set matters more than I first allowed.** In a first match, both sides were tuned in short trials of 120 games. That gave 0.52 to 0.69, and it flattered the learned player, since the trials often chose badly for the opponent. So every exploration was tried (`results/every-exploration-*`). The opponent does best at 1 or 1.4, and there runs 2 and 3 came out about level. The table above is a new match at these two settings, with other seeds.
- **The time is not equal to the last percent.** The learned player used from 1% less to 6% more than its opponent.
- **Not counted: the time spent on learning.** And the openings come from the same 2,401 as before.
- **The goal of ten times less search for equal strength is still not met.** 1,000 learned simulations hold their own against 3,000 to 5,100 playouts.

## ZERO-014: the policy inside the learning loop

**The loop is closed and works. It did not make the player stronger.**

`zero learn --policy` revises the evaluation and then the policy in every generation. Each has a gate of 100 games of its own, and the next games of self-play use what was accepted. Without the option the loop writes the same files as before, byte for byte. Settings are those of the first runs: 10 generations, 2,000 games each, 300 simulations. The policy may grow by 32 terms in a generation.

Closed loop against the player of ZERO-011 (evaluation from the first loop, policy taught afterwards), equal simulations, 800 games, points of the closed loop, ±0.03:

| Simulations | Run 1 | Run 2 | Run 3 |
|---:|---:|---:|---:|
| 100 | 0.509 | 0.477 | 0.575 |
| 300 | 0.504 | 0.452 | 0.584 |
| 1,000 | 0.522 | 0.495 | 0.544 |
| Evaluations alone, 100, 300 and 1,000 | 0.545, 0.522, 0.522 | 0.436, 0.430, 0.436 | 0.526, 0.509, 0.535 |

At equal processor time against conventional search, with the settings and match seeds of ZERO-011:

| | Run 1 | Run 2 | Run 3 |
|---|---:|---:|---:|
| Policy taught afterwards, mean of 8 matches | 0.592 | 0.550 | 0.529 |
| Closed loop, mean of 8 matches | 0.545 | 0.566 | 0.514 |

- **Better in one run, level in one, a little worse in one** at equal simulations. At equal time it is ahead of conventional search in 23 of 24 matches, beyond the margin in 13.
- **It had less to learn from.** The older policy had another 4,000 games at 600 simulations. The closed loop did without them, so the comparison is not of equal experience.
- **The gate is too coarse for the policy.** 100 games have a margin of 0.09, and most revisions gain less. Several that predicted held-out games better were rejected at 0.47 to 0.495, and others were accepted at 0.50.
- **Knotrail holds both.** A policy is part of the graph: a term holds its weight, and every place where it can fit is an occurrence that tests its cells. An accepted revision of either is a published commit, a rejected one a private trial. In a small run Knotrail's session gave the compiled policy's score in all 5,857 moves compared, bit for bit. Commits of an evaluation alone kept their identities.

### Thirty generations: longer training made it worse

The same loop, 30 generations in place of 10 (`results/long-loop-*`).

| | Run 1 | Run 2 | Run 3 |
|---|---:|---:|---:|
| Terms after 10 and after 30 generations | 93, 160 | 81, 160 | 144, 160 |
| Generation 30 against generation 10, 100 simulations | 0.509 | 0.542 | 0.441 |
| The same, 300 simulations | 0.443 | 0.506 | 0.439 |
| The same, 1,000 simulations | 0.421 | 0.501 | 0.440 |
| Equal time against conventional search, mean of 8 matches: generation 10 | 0.545 | 0.566 | 0.514 |
| The same: generation 30 | 0.460 | 0.493 | 0.461 |

- **The lead at equal processor time is gone.** Generation 30 is behind in 22 of 24 matches. The lead reported above holds for ten generations and not for more.
- **Two things add up.** Generation 30 is no stronger for the same simulations, and clearly weaker in runs 1 and 3. It is also slower, since it has more terms.
- **Strength stops rising after about ten generations.** In the ladders, each generation played 400 games against conventional search with ten times the simulations. Runs 1 and 3 fall afterwards, and run 2 stays level.
- **Likely reasons, not tested one by one.** The gate lets a candidate through at 0.50 of 100 games, so small losses add up. All three runs also ended at the limit of 160 terms.

### Why it stops getting better: under investigation

Every candidate of run 1 plays the holder it met again, 4,000 games in place of 100 (`zero rejudge`, ±0.014). This is one training run, and the picture can still change.

| Verdict of the gate | Candidates | Surely better | Surely worse | Open | Mean points |
|---|---:|---:|---:|---:|---:|
| Accepted | 21 | 7 | 4 | 10 | 0.511 |
| Rejected | 39 | 5 | 8 | 26 | 0.496 |

- **Up to generation 10 the gate is the weak point.** It rejected four candidates that are better: the policies of generations 2 and 3 (0.531, 0.538) and the evaluations of 8 and 10 (0.519, 0.532). Later there was only one more, the policy of 20 (0.522).
- **After it, the candidates themselves get worse.** The evaluations of generations 14, 15, 17 and 18 have 0.458, 0.465, 0.470 and 0.454. The gate rejected them, rightly. It let worse ones through as well: the policies of 12 and 18 (0.485, 0.479) and the evaluation of 27 (0.469).
- **The held-out games do not see it.** In generation 14 the fit brought the error on held-out games from 0.286 to 0.246, in generation 18 from 0.275 to 0.219, and both candidates play clearly worse. Held-out games come from the same players as the games learned from, so they cannot tell learning the game from learning these players.
- **It is not a lack of terms in those cases.** Both candidates have the terms of the holder, 93, and only other weights. The holder shows that better weights exist for the same terms. Whether more kinds of terms would lift the ceiling is another question.
- **Later players see less of the tactics** (`zero tactics`, `src/tactics.rs`). Six levels of 300 positions each, defined by looking ahead and not by the solver alone, answered with 300 simulations. The table has run 1. The solver says of a missed win whether the move still wins, only more slowly. Loss of value is what counts:

| | Generation 1 | 10 | 18 | 29 | 29, no policy | Evaluation of 1, policy of 29 | Conventional search, 300 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Does not prevent a double threat | 0.000 | 0.053 | 0.077 | 0.130 | 0.053 | 0.073 | 0.090 |
| Does not block a threat | 0.013 | 0.017 | 0.030 | 0.037 | 0.027 | 0.020 | 0.033 |
| Makes the double threat | 0.997 | 0.943 | 0.793 | 0.627 | 0.917 | 0.727 | 0.867 |
| Wins at once | 1.000 | 0.937 | 0.917 | 0.897 | 1.000 | 0.923 | 1.000 |
| Forces a longer win to the end | 0.630 | 0.630 | 0.660 | 0.653 | 0.580 | 0.630 | 0.663 |

  Every win at once that was missed was still a win afterwards, so that row shows slowness and no loss. The first row is a real loss. It comes from both parts, the evaluation and the policy, in about equal measure. It begins long before generation 10, while strength in matches still rises. The longer wins never improve. These positions come from games of weak players, and not from the games that a strong player reaches.
- **Solved positions say the same, with no opponent involved** (`zero exam`, 1,091 positions where a move can give value away, 300 simulations). The share of moves that keep the value goes from 0.857 in generation 1 to 0.887 in 7, and down to 0.843 in 29. Of the positions that generation 10 answered rightly, 29 fails in 77, and it gained 34. The squared error of the evaluation on them falls from 0.727 to 0.663 in generation 6 and rises to 0.880 in 29, while its error on its own held-out games keeps falling.
- **All three runs forget** (`zero exam --folder`, the first loops of 30 generations with the same 1,091 positions, `results/replication`). Share of moves that keep the value, with 300 simulations:

| | Run 1 | Run 2 | Run 3 |
|---|---:|---:|---:|
| First player | 0.857 | 0.864 | 0.842 |
| Holder at generation 10 | 0.883 | 0.883 | 0.872 |
| Last player | 0.843 | 0.860 | 0.855 |
| Since generation 10: right before and wrong now | 77 | 60 | 67 |
| Since generation 10: wrong before and right now | 34 | 35 | 49 |
| Net change in steps that replaced the evaluation | -33 | -9 | +6 |
| Net change in steps that replaced the policy | -10 | -16 | -24 |

  Taken alone, runs 1 and 2 are beyond chance and run 3 is not (McNemar, z of 4.1, 2.6 and 1.7). Only run 1 ends below its first player, and only in run 1 does the error of the evaluation on these positions keep rising. So the loss of what generation 10 knew repeats, and the reason seen in run 1 does not explain the other two, where the policy lost more than the evaluation.
- **Without the policy all three forget as well** (`exam --no-policy`): from the last evaluation up to generation 10 to the last of the run, 0.877 to 0.850, 0.879 to 0.860 and 0.873 to 0.860 (z of 3.0, 2.0 and 1.3). The last players do no better on this exam with their policy than without it (0.843 and 0.850, 0.860 and 0.860, 0.855 and 0.860). So the policy steering the search away is not the main reason: most of the loss is in the evaluation. The net changes by step in the table above do not show this, because what a new policy loses depends on the evaluation under it.
- **All three runs lose the tactics, and there the policy is the main reason** (`zero tactics --folder`, `results/replication/tactics-seed-N.txt`; run 1 is in `results/regression`). First player, last player, and the last player without its policy:

| | Run 1 | Run 2 | Run 3 | Conventional search, 300 |
|---|---:|---:|---:|---:|
| Does not prevent a double threat | 0.000, 0.130, 0.053 | 0.007, 0.103, 0.020 | 0.007, 0.090, 0.040 | 0.090 |
| Makes the double threat | 0.997, 0.627, 0.917 | 0.990, 0.613, 0.963 | 1.000, 0.663, 0.933 | 0.867 |
| Wins at once | 1.000, 0.897, 1.000 | 1.000, 0.883, 1.000 | 1.000, 0.900, 1.000 | 1.000 |

  Most of the wins not made at once are only slower, as in run 1. So there are two losses: tactics, mostly through the policy, and late solved positions, mostly through the evaluation. A remedy for one need not help the other.
- **Next, to tell the causes apart:** the same evaluations under old policies (`frozen-policy`), their error on games of all times and on solved positions (`replay`), both parts of a generation together (`joint`), all players against each other (`round-robin`), and the loop continued with one verdict reversed (`scripts/counterfactual.sh`).

### Starting some games from a position already in play

**Mixed starts raised the match score in all three runs.** At generation 15 the mean share of points against conventional search with ten times the simulations rose from 0.4163 to 0.4975. Only seed 3 scored above half. The three runs still lost ground on making double threats.

This was a shorter test of ZERO-014, with 15 generations of 600 games each. The baseline always began on an empty board. In the other loop, half the games began after 2 to 25 moves. Of those starts, a third came from random play, a third from earlier players with some random moves, and a third from choosing the largest disagreement between two earlier evaluations among eight positions. Until earlier evaluations were available, all these starts were random. The learner received no answers with them.

Each player had 300 simulations per move. The match used 500 openings with both colours against conventional search at 3,000 simulations. The exam used the same 742 solved positions throughout. The arrows go from generation 10 to 15. For the last column we switched off the learned policy and kept all 300 simulations.

| Seed | Start | Match points | Positions kept | Gained / lost | Kept without policy |
|---:|---|---:|---:|---:|---:|
| 1 | Empty | 0.4505 → 0.4400 | 642 → 628 | 21 / 35 | 639 → 644 |
| 1 | Mixed | 0.4175 → 0.4895 | 650 → 654 | 22 / 18 | 654 → 647 |
| 2 | Empty | 0.4370 → 0.4180 | 645 → 641 | 23 / 27 | 641 → 641 |
| 2 | Mixed | 0.4515 → 0.4790 | 651 → 652 | 28 / 27 | 657 → 670 |
| 3 | Empty | 0.3935 → 0.3910 | 658 → 649 | 22 / 31 | 646 → 653 |
| 3 | Mixed | 0.5010 → 0.5240 | 655 → 657 | 28 / 26 | 648 → 654 |

The baseline lost more answers than it gained in every run. Mixed starts gained a net 4, 1 and 2 answers, small changes beside the 18, 27 and 26 positions each player forgot. Switching off the policy leaves a final advantage of 3, 29 and 1 answers for mixed starts. The contribution of the policy varies by run.

On the open tactics, the mixed players made the double threat in 261 → 234, 280 → 269 and 262 → 241 positions out of 300. At generation 15, taking the policy away raised those counts to 293, 294 and 288. Many missed moves still win more slowly. On defence the mixed players allowed a double threat 16, 9 and 18 times, against 23, 21 and 26 for the baseline. The sealed set stayed closed.

**Limits.** Starting later shortened games. The mixed runs supplied 25–28% fewer training positions at the same game count. The matches measure simulation budgets, and the difference in processor time is unknown. The same openings and questions recur across seeds. The near-even mean leaves open whether the gain lasts to generation 30 or holds at equal time.

The [results](results/experiments/) include every generation for seed 1, the two checkpoints for all seeds and the final Knotrail commit of each run. Training counts sum the five non-overlapping windows ending at generations 3, 6, 9, 12 and 15. To repeat the comparison after a release build, run

```sh
for seed in 1 2 3; do
  scripts/experiment.sh --train-only baseline "$seed" 15 600
  scripts/experiment.sh --train-only starts "$seed" 15 600
  (cd work/experiments && ../../target/release/zero compare \
    --files "baseline-$seed-15-600/learning.knotrail,starts-$seed-15-600/learning.knotrail" \
    --reference 10 --generation 15)
done
```

### When Connect Four is done

The owner's criteria of 27 December 2026 for moving on to another game. How each is measured is a proposal.

| Criterion | Measured by | Today |
|---|---|---|
| Sustained learning over 50 to 100 generations | Later players beat those 25 generations older, beyond the margin of 4,000 games | The original runs stalled around generation 10. Mixed starts have only been tested to 15 |
| Three independent training seeds | Every criterion holds in each run by itself | Only one of three mixed runs reached half the match points at generation 15 |
| Ahead of tuned search at equal compute | `every-exploration`, against the best setting of the opponent | At 10 generations by a little, at 30 no |
| As strong with 10 times fewer simulations | 0.50 or more against 10 times the playouts | Mixed starts at generation 15 scored 0.4895, 0.4790 and 0.5240 |
| Keeps what it knew | Solved positions once answered and lost again, and games against all earlier players | All three mixed runs still lost individual answers and missed more double threats |
| Better on solved positions never seen | `exam` | The 30-generation runs declined after generation 10. Mixed starts held roughly level to 15 |
| Tactics of growing depth | The six levels of `zero tactics`, with search and without | No consistent improvement in forcing longer wins |
| Learned terms are shown to matter | Removal and restoring, in matches and in single positions | Shown for the first players and in 36 chosen positions |

## Playing without search

**The move policy learned to play on its own.** At generation 15 it outscored the greedy value in all six runs against the same opponent. Among the mixed starts, its mean score rose from 61.80% at generation 10 to 64.93% at 15. Among the empty starts it fell from 62.10% to 59.87%. Sustained improvement remains an open question.

![Points without search across all 15 generations of six Connect Four runs](results/depth/direct.svg)

The [generation records](results/depth/direct.txt) compare two decisions. The **direct policy** takes the highest learned score among legal moves on the board as it stands. It never plays out a move, even to check for a win. The **greedy value** evaluates each immediate successor and uses the rules for terminal outcomes. Both take the first highest score in move order and run zero simulations. The greedy player's perfect immediate wins follow from that terminal check.

I used a fixed conventional opponent with **30 simulations per move** so that both players had room to improve. Random play scored 6.0%. Each checkpoint played both colours from the same 500 four-move openings. This is a different match from the 300 against 3,000 simulations above. The exam and the open tactics are the same. The chart repeats unchanged holders and leaves the line blank before the first accepted revision of that component.

| Mixed start | First direct policy | Peak direct policy | Generation 15 | Greedy value at 15 | Direct moves keeping value at 15 |
|---|---:|---:|---:|---:|---:|
| Seed 1 | 24.20% at 7 | 56.60% at 14 | 55.50% | 49.60% | 471 / 742 |
| Seed 2 | 33.00% at 2 | 66.10% at 14 | 65.20% | 48.40% | 496 / 742 |
| Seed 3 | 46.90% at 1 | 78.55% at 5 | 74.10% | 45.50% | 533 / 742 |

**Which skills transferred?** Across the three mixed players at 15, the policy blocked 652 of 900 immediate threats. The greedy value blocked 197. The policy finished 314 longer forced wins against the test defence, compared with 118 for the greedy value. Yet it took only 476 immediate wins and created 379 double threats, compared with 900 and 442 for the greedy value. Each total covers the same 300 tasks answered by three players. It counts moves meeting the specified tactic, so a slower winning move can miss the target.

Seed 3 is a useful warning. From generation 5 to 15, its direct policy improved from 517 to 533 correct exam answers while the number of double threats it made fell from 149 to 132. Its match score fell by 4.45 percentage points. Tracking one of these measures alone would miss part of what changed.

### A first test of compositional learning

**Can an existing pattern change the meaning of another?** The experiment in [compose.rs](src/teach/compose.rs) gives the policy one extra operation. A learned weight contributes to the score of a move when pattern A fits there and pattern B fits at least one *different* legal move. A and B can be the same pattern. The operation compares legal moves on one board. It has no definition of a line, threat or reply.

Each of the three mixed runs supplied separate trials at generations 10 and 15. Each trial used the 600 games the checkpoint plays next. We taught on search visit shares from 540 games and reserved every tenth game for measuring prediction. No solved positions or tactic labels entered the fit. The trials started independently from their saved policies. No change was fed back into self-play or qualification.

1. Fit the existing weights. Among moves where A fired, compare the mean difference between visit share and predicted probability with and without B elsewhere. Require at least 32 examples on each side. Rank pairs by the squared difference weighted by the two sample sizes.
2. From that common fit, either refit the weights alone, add 32 ordinary move templates using the existing learner, or add 32 of the ranked relationships. Fit all weights again with the same examples, batches and passes in each case. Each new term adds one adjustable weight.
3. Remove the 32 relationships after fitting, keeping all the other weights unchanged. This tests whether those relationships contribute at inference. Also play the composed policy directly against the two controls, without search.

| Policy | Mean error predicting search visits, lower is better | Mean points against 30 simulations |
|---|---:|---:|
| Stored checkpoint | 0.259980 | 63.37% |
| Refit existing weights | 0.247982 | 61.67% |
| Add 32 ordinary templates | **0.242415** | 62.88% |
| Add 32 relationships | 0.244918 | 62.71% |
| Remove those relationships after fitting | 0.249898 | 61.99% |

Error is mean KL divergence from the search visit distribution on held-out games. Each checkpoint carries equal weight. [Seed 1](results/depth/depth-1.txt), [seed 2](results/depth/depth-2.txt) and [seed 3](results/depth/depth-3.txt) include the counts and matches.

**The relationships helped predict search visits in all six trials** compared with both the refit and the removal. They beat extra ordinary templates on that measure in only two trials. In direct matches the composed players scored 49.34% against extra templates and 49.71% against refitting. The six trials reuse openings and two checkpoints per training seed. These scores give no clear evidence of a playing advantage.

The [first seed at generation 10](results/depth/seed-1-gen-10.composition) used just eight distinct patterns in its 32 relationships. All eight came from generation 10 and shared two cell tests. Each `elsewhere A B weight` indexes the move terms from zero. The concentration suggests testing whether relationships between *different* computations are more useful. A next experiment could let the learner combine its own earlier relationships and compare against the same number of ordinary terms, with removal at each depth. The current pilot establishes one layer of reuse. It has yet to show discovery of a forcing sequence.

Run `scripts/depth.sh` after building and training the six pilots above. The saved compositions are standalone experimental files outside the Knotrail learning graph. To repeat the removal test without training, run

```sh
target/release/zero direct --files results/depth/seed-1-gen-15.composition
```

### How much search can the policy replace?

The [search-free study](results/composition/README.md) covers all 2,401 four-move sequences in both colours. The three generation 15 mixed-start policies averaged 64.60%, 55.41%, 40.46%, 25.88% and 19.24% against conventional MCTS at 30, 50, 100, 300 and 1,000 simulations respectively.

Seed 3's generation 5 policy, selected earlier against 30, scored above half against 100 on each of five fresh match seeds. Its mean was 52.14%. By generation 15 that fell to 49.11%. No final policy cleared 50% on any repeat. The next milestone is to beat 100 without search across all three training seeds while retaining earlier tactical skills.

Recursive relationships reached depth eight on replay. Ordinary templates still won the average head-to-head comparison against every depth. In a separate imitation study the teacher improved from 632 to 679 correct answers on 742 solved positions as search rose from 300 to 10,000 simulations. The direct students showed no consistent improvement. The linked study includes individual removals, timing limitations and results as student search was withdrawn.

### Cumulative learning and retention

The [retention investigation](results/retention/README.md) follows the structural, activation, causal and behavioural effects of every published change to seed 3's move policy from generations 5 to 15. All 136 early terms survived. Across the solved and tactical tests 202 earlier answers were lost and 187 new ones appeared. The [decision explorer](results/retention/explorer.html) shows each loss and the effects of reversing individual changes.

One of five training orders in RETAIN-001 reached the three original targets simultaneously, with 54.88% against 100 simulations, 536 solved answers and 150 double threats. The frozen policy scored 54.79% on five new opponent streams. On the new position population it made 141 double threats against 139 early and 125 late, but kept 528 solved answers against 537 late. The other two training seeds improved their match scores and stayed below half. The reserved sealed set stayed closed.

In six smaller 100-generation runs, extending replay from three to six generations improved final direct strength in all three seed pairs. Tactical performance still deteriorated in the later generations. The priority is to preserve earlier capabilities as new ones are learned. Recursive depth expansion is on hold.

### When should an old computation influence a move?

The [30-generation study](results/context/README.md) tested three histories with 300 simulations per move. Changing only old policy weights reduced mean open double-threat creation from 254 to 197 out of 300. Adding only new terms reduced it to 231. Changing both reduced it to 190. Among 1,793 separately sampled solved positions, 117 defeated all three final players. Just five were correct early and lost later in all three runs.

Averaging both the policy and evaluation scored 53.02% against the earlier players and 55.93% against the later ones in follow-up matches. It recovered 154 of 288 lost answers and surrendered 88 of 207 new ones. Giving 24 old patterns a learned second weight conditional on a nearby observation failed to outperform 24 ordinary patterns on solved accuracy with the same replay and fitting budget.

The [bounded replay study](results/rehearsal/README.md) follows a separate experiment with six methods, three seeds and 120 policy-only updates per run. Using the affected terms to select historical examples more than doubled recall of drops in teacher support. Even retrieving every observed drop failed to preserve mean solved accuracy and forced wins. Agreement with earlier search alone is a weak test of cumulative learning.

### What should Zero remember?

The [future value study](results/future/README.md) measured the effect of exchanging one replay slot while holding subsequent training data and fitting budgets fixed. Across 576 pairs the correlation of effects under different training and evaluation samples was −0.022. Predicting terminal game outcomes on two seeds and deploying the ranker on the third produced 37.95% against MCTS 100 after 100 policy updates, versus 39.87% for uniform replay. The strongest control averaged the starting policy and the uniform endpoint. It reached 44.50% on three fresh match streams, improving over the start in all three training seeds. The joint retention goal remains open.

In 112 of the 152 previously completed forced wins that Uniform lost, Zero chose a winning first move and broke the line later. Keeping its first move and restoring the original player for subsequent turns recovered 94. A follow-up trained two students on identical self-play streams with a shared memory of complete games. Retrieving neighbouring decisions together had no consistent advantage over sampling individual decisions. The next question is whether a learner can discover the value of preserving related decisions together from their later consequences.

### Can Zero complete a strategy against every legal defence?

The [strategy investigation](results/strategy/README.md) revisits the sampled forced wins above. Across three seeds and 300 positions, the original direct policies completed 293 sampled lines but won against every possible defence on only 55. After 100 uniform-replay updates, 27 guarantees had been lost and eight gained. Sixteen of those 27 losses were invisible to the sampled test. The [interactive example](results/strategy/case.html) demonstrates the difference between restoring a particular continuation and covering every reply.

On a separate fresh population a 1% moving average retained 51 of 63 starting guarantees and gained 11. Its confirmed search-free score against MCTS 100 was 45.29%, compared with 44.54% for the two-checkpoint average and 39.59% for the experimental player. A learned relationship over two consecutive turns changed individual moves but gave no demonstrated gain in complete strategies. Both forms of averaging remain controls.

### Research targets

These are ambitions for Connect Four. The search budget and the direct policy should be reported separately so that increased deliberation cannot hide lost knowledge.

| Measure | Next | Stretch |
|---|---:|---:|
| Points against ten times the simulations | 60% | 75% |
| Points against a hundred times the simulations | 40% | 50% |
| Points at equal processor time | 65% | 80% |
| Solved positions kept | 95% | 99% |
| Double threats made | 95% | 99% |
| Generations of sustained learning | 100 | 1,000 |

## ZERO-015: Knotrail as the only place of the loop's state

Before this, the loop kept its state in memory and wrote text files. A copy was published to Knotrail afterwards, and a stopped loop could not go on. Now the state is a Knotrail repository and nothing else (`src/cycle.rs`, `src/knot/learning.rs`).

- **A step is one commit on main.** It holds what was learned and how far the loop has come, together. A rejected candidate is the tip of a branch of its own, and main then notes the step.
- **The games are not stored.** They follow from the player and the setup, so they are played again after a stop. That costs up to three generations of self-play.
- **Same results as before, small run.** With and without a policy, three generations of 300 games gave the old loop's text files byte for byte.
- **It goes on after a kill.** The same run was killed 26 times with `kill -9` at random moments, with another number of threads, and ended at the same commit as the run without a stop. A test does the same at every step by opening the file again. Another stops a rejection on purpose at both of its gaps, between branch and candidate and between candidate and main. Loss of power was not tried.
- **Another setup is refused,** so two experiments cannot mix in one file.
- **Knotrail's own run agreed** with the compiled player on all 99 positions and 663 scores of moves compared, bit for bit.
- **A run of full size gave the same too.** Run 1 again with 30 generations of 2,000 games: all 30 players and the held-out positions equal the old loop's files byte for byte (`results/stored-loop-seed-1.txt`).
- **Time to store is small.** 60 steps, 21 accepted and 39 rejected, took 8.9 s of 1,528 s together. The median step took 52 ms, the slowest 1.5 s. It grows along the run: a median of 41 ms in the first 20 steps and 77 ms in the last 20. The players grow as well, so the length of the history alone is not measured. Opening took 156 ms at the end.
- **Space is the cost.** 3.1 MB after 3 generations and 55 MB after 30, about 0.9 MB a step. The old loop's text files of the same players and candidates have 1.8 MB, 30 times less. Every rejected candidate stays, since a branch reaches it.
- **Memory:** the whole program peaked at 914 MB. How much of that is Knotrail's was not measured, nor the peak of the old loop.
- **What this does not show.** The search still computes with the compiled evaluator. There, Knotrail is a store and not the runtime.
- **Compaction does not help.** On a copy of the finished file (`perf compaction`): 55,185,408 bytes before, 54,995,736 in the pack of all 40 branches, and the database keeps its size. Main alone packs into 20,829,984. So 62% of the space is there for the branches of rejected candidates.
- **An independent check** by another agent, in its own clone and with a seed not reported here (seed 2, 4 generations of 300 games): all seven exported files equal the old loop's byte for byte. Kills at random moments in five runs and 12 stops planted inside a step all ended at the commit of the run without a stop. The learner, the search and the matches are the same code in both loops, so the equality says that nothing is lost on the way through Knotrail. It does not check the learner a second time. The run of full size was not repeated.
- **A gap it found, now closed.** The stored setup had the options and no version of the program, so a loop opened with a later build would have gone on under other rules without a word. The setup now begins with a version of the rules (`src/setup.rs`), and a loop of other rules is refused. It is also an encoding of our own, and no longer Rust's debug text. Files of the first loops are still read and continued, as rules 1.

Friction found in the engine's interface: a program cannot ask whether an occurrence exists, short of a failed `get`. And publishing to a new branch takes two calls, `branch` and `publish`, so a stop in between leaves a branch at the old commit. The loop repairs that when it does the step again.

## ZERO-010: one learned term decides

`zero moments` looks for positions where the whole player keeps the exact value, and the same player without one learned term gives it away. All positions are from its own games, with 14 stones or more, and the exact solver judges every move. 300 simulations a move, 400 games for each training run.

| Training run | Positions where moves differ in value | The whole player keeps the value | Pairs of position and term | Value given away without the term | Value saved without the term | The same at 100, 200, 500 and 1,000 simulations: given away, saved |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1,972 | 1,778 | 118,320 | 1,744 | 1,569 | 23, 20 |
| 2 | 1,806 | 1,628 | 242,004 | 3,315 | 2,856 | 68, 45 |
| 3 | 1,932 | 1,741 | 193,200 | 2,014 | 1,896 | 31, 20 |

- **There are positions where one term decides,** at every search budget tried. 36 of them are in [Zero Arena](arena/README.md), where a term can be switched off and on again.
- **They are chosen, and not typical.** Taking out a term changes the result in 2 of 100 cases, and in 47% of those it helps. A single term is worth little in a single position. Over whole games the loss is clearer (ZERO-003).
- This is not the goal of ZERO-010, which is terms made from other terms. That has not been started.

## A second consumer: where the universal graph learner spends its time

The owner asked for this. An isolated copy of the learner of QLM's research (bundle `qlm-universal-revision-20261227`, Knotrail 0.7.7) was measured in retired instructions. The original was not touched. Nine studies, one seed each. **Every fit and every test gave exactly the frozen result, in every variant.**

| Share of instructions | Training, 167 G | Testing, 148 G |
|---|---:|---:|
| Naming values (`Operations::identity`) | 25% | 38% |
| Commit | 18% | 9% |
| The learner's own operations | 16% | 29% |
| `Session::new` | 3% | 1% |
| Engine work in `observe`, without the above | 27% | 10% |

- **Two small changes in the learner save 30% of training and 32% of testing.** Copying a value in one pass before it is hashed: 17 and 24%. Keeping the last 64 committed graphs: 14 and 8%, for at most 23 MB.
- **Much is built again.** 510 of 512 runs of one study use a graph that was built before, 77 of 109 of another. Committing one operation more on a graph that is held costs 0.3 to 1.6% of committing the whole graph, in the large studies.
- **Incremental execution cannot help it.** Correcting one symbol of the input costs as much as a new run, because every operation reads the whole input.
- **It is no case for prepared regions.** The engine's own work is 4 to 45% of the program in the larger studies, and one operation costs 5,000 to 220,000 instructions. The engine work for one operation, about 62,000, is like that of Zero (78,000).
- There is no checkpoint to measure: its model is a JSON file (at most 1% in the larger studies) and its store is in memory.
- QLM itself opens no compute session. Its long documents are slow because of how it encodes them. This is from the session that works on QLM and was not measured here.

## What an independent review found

A second agent read the code for defects that would make a result wrong. It found no error of sign or attribution, and checked the solver's bounds, the timing and the match bookkeeping. It did find these, and the first two changed what is reported:

| Finding | What was done |
|---|---|
| Two learned players never draw a random number, so a match of "100 games" was at most 98 distinct games, with repeats | Fixed. Every game of a match now starts from a different opening: 2,401 four-move openings on Connect Four, 72 two-move openings on tic-tac-toe. Everything was run again |
| The gate accepted at 0.500, which is close to a coin flip | Kept, and said here. A bar of 55% was tried and stalls on tic-tac-toe, which good players draw. The gate protects against clear regressions and does not certify an improvement. Improvement is measured against playouts |
| Held-out games are never trained on, but the same positions occur in both sets | Open. It matters most on tic-tac-toe, where nearly every position is in both |
| The interval assumes independent games, and is 0 when all results are equal | Open |
| The solved positions are those the solver could finish, and come from weak play | Open. All players get the same positions |

## Defects found on the way

| Defect | Fix | Test |
|---|---|---|
| Two positions got the same key in the search table, and the run stopped (seed 2 of the first runs) | The table is keyed by the position itself | No test of its own |
| A fit of the weights left the held-out error at 1.35 where it had been 0.32, in every generation from 7 on (seed 2). The gate rejected all four candidates | A fit that ends worse than it began is thrown away and tried again with smaller steps | `a_fit_never_ends_worse_than_it_began`. It also shows that the same steps without the check end worse. It uses made-up data, not the positions of seed 2 |
| The first learner grew templates one cell at a time from the model only, and learned nothing on Connect Four | Beam search over templates | None |

## Limits

- **Settings were chosen during the run** by looking at Connect Four results, and were not fixed in advance: the beam, the penalty for size, and the rule against templates that say the same.
- **One training run a seed.** The first complete set of runs, before the fixes above, gave similar numbers and is not reported.
- **Processor times were measured on a busy machine.** The ratios in the head-to-head table are the most reliable.
- **Small games.** Nothing here says how this does on Othello, chess or Go.
- **Not done:** the search comparison (SEARCH-001 and 002), other games, learning to search, and any link to QLM's acquisition code. The learner here is its own.

## Where this leaves the idea

**The loop is not the problem.** Self-play, search, revision, qualification and a versioned graph all work together, and the cost of a generation is minutes.

**The learned value is the problem.** It is good enough to order moves, which is why search needs five times fewer simulations. It is not good enough to judge a position, which is why the player without search loses and why more learned simulations stop helping.

There are two possible reasons, and ZERO-005 points at the first for tic-tac-toe:

- **What self-play teaches.** Only the positions that play reaches, and with noisy targets.
- **The form.** A weighted count of local patterns is one layer. AlphaGo Zero's network is a deep composition. On Connect Four this may well be the limit, and it is untested.

What I would try next, in this order:

1. **Wider self-play, measured against the tic-tac-toe ceiling.** Start games from positions that play does not reach by itself, and choose them where the learned value and the search disagree. Proved values alone were tried and did not help. The target is exact: from 92% to 98.7% without search, and from 98.9% to 100% with it.
2. **Depth.** Let a term be computed from other terms, so that the learner can build "a threat that the opponent cannot answer" out of threats. This is where QLM's acquisition of guarded computations would be tested on a problem with an objective score.
3. **A cheaper graph.** Carry the counts down the tree, so that a simulation costs a few hundred tests, not thousands. The factor of 7 to 9 in cost is what stands between "fewer simulations" and "less time".
4. **A real gate.** More games, or a sequential test, and positions held out by state.
5. **The board seen from one side in the graph,** so that a move changes one cell. The learned terms then need both sides, which changes the model.
6. Only then a larger game.

## Run it again

```sh
scripts/check.sh
cargo run --release --bin zero -- truth
cargo run --release --bin zero -- ceiling             # ZERO-005, exact values
cargo run --release --bin zero -- ceiling --visited   # exact values of visited positions
for s in 1 2 3 4 5; do cargo run --release --bin zero -- learn --game tic-tac-toe --seed $s --generations 8 --out work/ttt-$s; done
for s in 1 2 3; do
  cargo run --release --bin zero -- learn --game connect-four --seed $s --generations 10 --games 2000 --sims 300 --out work/c4-$s
  scripts/evaluate.sh work/c4-$s c4-seed-$s 6 --seed $s --games 2000 --sims 300
done
```

The outputs of this run are in `results/`. A run is deterministic for its seed. Times are not.

## Prospective consolidation and offline sleep

The [consolidation report](results/consolidate/README.md) compares six self-play configurations and seven learning schedules sharing continuous controls. At 100 additional steps, slow policy guidance retained 45 of 50 guarantees and acquired nine. At 500 it retained 21 and acquired 13. Five-generation sleep improved the direct score by 0.37 percentage points in the last session at step 100 on repeated match streams, with a gain in one training seed. That session lost ten guarantees and acquired five.

A separate private search at the first divergent decision on each historical refutation raised the guarantee count on a second population from 25 to 41. The gain in match score varied across seeds and opponent streams. All checks used open populations. [Replay the defensive witnesses](results/consolidate/case.html).

## Counterexample-directed repair

On three different training histories, first-divergence repair raised fresh guarantees from 51 to 71, compared with 60 for revisiting the failed roots. The first exact error occurred later than the first divergence in 85 of 172 training failures. Repeated repair had 69 guarantees at step 500 versus 49 without repair, while scoring 32.35% versus 36.25% against MCTS 100. The [research report](results/repair/README.md) tracks turnover and later acquisitions separately. The [interactive example](results/repair/case.html) shows why one corrected decision can expose a different refutation. All panels were open.

## Complete repair sets and strategy qualification

[STRATEGY-001 through 007](results/capability/README.md) compared joint fitting with independent decisions and five matched permutations. Joint fitting copied all historical corrections in 145 of 170 sets, but still lost 23 of those 145 when the refit played the rest of the game. True group membership showed no reliable advantage over shuffling.

At step 500 a learned handoff retained 71/71 reference guarantees across the original three histories, added three, and scored 36.61% against MCTS 100. [Both component policies could be defeated separately on each new win](results/capability/case.html). The lead over sleep varied across opponent streams. Three independent histories kept 68/80, below the 90% goal. On fresh panels the two cohorts kept 132/140 and 177/202, adding eight and 17. None of the final handoffs selected a joint fit. All panels were open.

## Routing qualification

On 28 December 2026 ROUTE-009 used one evaluation of the repository's reserved Sealed population after freezing the [protocol](results/route/protocol.md), six sets of players and [source and player fingerprints](results/route/freeze.sha256). This consumes the independent holdout for these comparisons. The players receive no solver labels or search during play.

Two local verifiers agreed on all 99,000 checks over 600 forced-win roots. The hierarchical player kept 60/61 original guarantees and added one in histories 101–103. In histories 1–3 it kept 71/80 and added four. All five additions defeated every defence on positions where both component policies could be refuted. Ten original guarantees were lost. The seed-101 contextual intervention on term 176 won all 21 target strategies during fitting, then kept 22/26 and added none on the reserved population.

A fixed switch at 24 stones also covers all three original showcase wins. This comparison emerged from reviewing the threshold sweep. The predetermined midpoint of 21 covered one. The [ROUTE report](results/route/README.md) compares simpler controls and storage costs. [Inspect the handoffs and learned activation](results/route/case.html). Future independent qualification requires a new population.

## New specialist qualification

On 28 December 2026 SPECIALISE-008 reserved a fresh independent stream after [freezing the players and protocol](results/specialise/freeze.sha256). The previous candidate population was regenerated solely to exclude its boards. The [new stream](results/specialise/stream.txt) is now reserved for reproducing this assessment and cannot serve as another independent test.

The [SPECIALISE report](results/specialise/README.md) compares two diagnostic ceilings. Across six histories on 600 open roots, choosing one of 100 experts perfectly at each root covered 457 wins. Reconsidering the choice at each decision covered 1,093. Sharing compiled templates lowered mean storage for 100 policies from 22.68 MB to 531 KB.

Twelve prospective 500-step runs compared learned and fixed-phase guidance. On the fresh holdout, the learned selector kept 95/146 step-100 guarantees and acquired 22. The five-specialist bank at step 500 allowed 251 wins with perfect root choice and 362 with perfect switching. The search-free player secured 117, with only one outside its specialists’ union. All 144,000 deployed verdicts agreed across two local verification implementations. [Inspect the trajectories](results/specialise/explorer.html).

## Selection with frozen specialists

On 28 December 2026 SELECT replayed the previously evaluated SPECIALISE population as a historical comparison. SELECT-009 drew a [new stream](results/select/stream.txt) after [freezing the candidates](results/select/freeze.sha256). The prior reserved candidate pool was regenerated for exclusion only. These populations are now used.

The [SELECT report](results/select/README.md) follows six histories for 500 more self-play updates with all five specialists fixed. Redirecting calls to newer specialists back to the earlier selector recovered 40 of 51 historical losses. The new qualified selector reached 145/362 on the historical panel and 214/392 on fresh roots. It retained 123/146 and 164/182 earlier guarantees respectively. Neither panel met both percentage targets. Direct play improved from 37.54% to 39.01% against MCTS 100 at about 1.94 times the cost per move. [Explore four complete strategies](results/select/case.html).

## Generalisation with five frozen specialists

On 28 December 2026 the [GENERALISE study](results/generalise/README.md) reproduced all 480 SELECT rules and continued the same learning process to 1,000 steps. It improved on three additional tactical samples by 27 guarantees in total. On a [separately drawn local holdout](results/generalise/sealed.txt) it improved from 177 to 185. The 95% paired board bootstrap interval on that last gain ran from −2 to +19. The new [stream](results/generalise/stream.txt) is spent.

The primary player realised 46.8% of the available guarantees and retained 85.3% of the original identities on the holdout. Both missed target. Across the four new samples, 622 of 827 missed strategies still had a feasible continuation after the first move. Reducing the five policies to a 128-term imitation cut decision time from 4.92 to 0.92 microseconds while reducing score against MCTS 100 from 39.31% to 34.41%.

## Continuation learning with matched budgets

On 28 December 2026 [CONTINUE](results/continue/README.md) located the first loss of switching potential on each of 827 prior failures. Of 622 later failures, 375 occurred while the same specialist still controlled the decision. Three self-play schedules trained for 1,000 additional updates per history without changing the five underlying specialists. The two [new streams](results/continue/streams.txt) were used after the [freeze](results/continue/freeze.sha256) and are spent.

The entry selector held 327 guarantees. Intermediate and random starts each gave 328, reverse training 324. The intermediate player kept 309 of the entry wins. Its intention memory gave no net benefit over keeping just the previous owner. Neither independent population met both targets. Of 380 remaining misses, 278 still had a viable opening. A separate guided pilot rose from 42.58% to 51.30% against MCTS 100 as the rollout cap at disagreements rose from zero to 100, with about 204 times the CPU cost per move.

## Adversarial responses and achievable wins

On 28 December 2026 [ADVERSARY](results/adversary/README.md) distinguished losing the theoretical win from losing the ability to win with the bank. At 144 early exits, 319 of 323 proposed moves preserved a theoretical win, but just 158 preserved an achievable one. In the full 380-case diagnostic, 257 corrections worked from the changed decision and 89 worked from the original root. The two [fresh panels](results/adversary/sealed.txt) are now spent. The challenger with refutation replay gave 349 wins against 346 at entry and 354 with uniform sampling. Neither target was met on either panel.

[Experiment dispositions and local storage measurements](results/maintenance/README.md) preserve the evidence for completed studies and document what was removed.

## Shortcuts that keep the controller

The [EARLY-EXIT study](results/early-exit/README.md) corrected the GENERALISE early exit, which played the right move but often left the wrong specialist in control. In the three histories where that matters, 19–28% of its shortcuts could change later play. The corrected exit brought this below 1%, but no shortcut met the rules fixed beforehand. Finding each active template once instead of twice gave the full selector's exact decisions for 31–35% less CPU in all six histories, and 22–30% in the later merged build. It is now [the default](results/one-pass/README.md). No sealed key was drawn.

## Can Zero predict which wins it can finish?

On 28 December the [CAPABILITY study](results/achievable/README.md) trained a selector on six frozen banks for another 1,000 updates. On 4,800 new boards, 13,821 proposed moves kept a theoretical win, 1,810 could win with perfect use of the five specialists and 885 could win with the entering selector. These are proposal counts at disagreements. The execution predictor ranked moves correctly in 54.84% of the 516 same-board comparisons where one proposal could finish and the other could not.

The primary direct correction gained eight guaranteed wins and lost four across 28,800 history–board pairs. The net change of four had a paired 95% board interval of −3 to +11. The result fell short of both targets, with 44.65% of available strategies realised and 79.90% of the generation-100 wins retained. The one-pass player remains the default.

The best use of the forecast was deciding where to spend a rollout. With [equal rollout counts across concurrent games](results/rollout-budget/README.md), prioritising uncertain execution scored 41.37% against MCTS-100 at the primary budget, versus 41.04% for the previous gate and 40.47% for random allocation.

A [separate sixth specialist](results/realise/README.md) produced 95 guarantees outside the original five's reach and lost 421 entry wins. [Restricting when it could intervene](results/handoff/README.md) traced the largest loss to permitting a first handoff later in a strategy. A historical qualification rule produced a small secondary gain, prompting [two prospective refits](results/handoff-replica/README.md).

The [offline recovery test](results/archival/README.md) covers the inactive historical repositories, their database sidecars, the Git history at `9cfbc75` and vendored build inputs. Both the finished and interrupted benchmark histories reproduced all 31 expected hashes.

On eight further panels both [historically qualified refits](results/handoff-replica/README.md) kept all 1,473 entry wins and added 15 and 10 respectively. Their direct playing score rose by 0.61 percentage points on average. Only two acquired wins were shared. Original retention stayed near 84%, and both refits used more CPU. This qualified a small improvement over the entering player while leaving the earlier loss unresolved. [Inspect the five-way results by history](results/achievable/explorer.html).

## Can the two refits keep each other's gains?

[ACCUMULATE](results/accumulate/README.md) gave A first refusal, then B, then the entering player. This direct rule kept all 1,473 entry wins and added all 23 refit gains. On four fresh panels it kept 728 and added 13. It scored 40.22% against MCTS-100 versus 39.20% for entry at 1.88 times the decision CPU. Adding the historical gate covered every gain of all three rules but brought back its eight losses on replay and seven on fresh boards. Earlier players from the same histories had won 35 of the 36 combined replay gains.

The primary learner protected every training win through 500 proposals per history. On fresh boards it added ten guarantees and lost five, a net change with a paired 95% board interval of −2 to +13. Allowing training losses yielded 30 gains and 24 losses. Neither method achieved even two consecutive accepted revisions with positive gains and no losses on the fresh boards. The fixed rule's successful combination leaves sustained learning unresolved.

## Can Zero use the full history of a behaviour?

The [immutable behaviour study](results/behaviour/README.md) tried seven whole rules and seven projections onto single routing cells from the same parent. Whole rules won two more fresh guarantees, with paired 95% board interval 0 to +5. Moving the seven whole rules to the end of the original 500 proposals also changed the result by two. Every order including eight shuffles lost two entry guarantees. No tested path achieved two consecutive positive, lossless steps on the new panels.

A+B retained all 737 entry wins and added six. Across both prospective draws it has kept 1,465 and added 19 on the same six histories. A+B is the experimental preservation baseline. The default player remains unchanged.

Zero then used all 896 frozen configurations per history as teachers. Of 768 sampled training failures, 731 had at least one working repair in isolation. Of 1,549 distinct proposals, 1,529 cost at least one protected training win. Seventeen passed strict qualification. The [compact changes](results/behaviour/deltas.txt) gained four guarantees and lost one against A+B on new boards, a net difference of three with interval −1 to +8. They scored 40.40% against MCTS-100 versus 40.47% for A+B. All ten gains relative to entry were historical recoveries. None exceeded the union of the individual components. This study distinguishes recovery from discovery and reports composition as an overlapping diagnostic.

## Can conflicting decisions share a routing cell?

[INTERFERE](results/interfere/README.md) identified a two-sided conflict in 1,526 of 1,529 damaging proposals. The [offline explorer](results/interfere/explorer.html) shows one gain and one loss for each. The exact best lossless union of compatible recorded writes gained 29 training guarantees, matching the earlier greedy learner. No pair of individually damaging proposals achieved a lossless gain.

Inside the same addresses, binary conditions on existing learned templates and votes restored 730 of the 731 previously repairable failures. All six histories completed ten consecutive lossless training revisions when each step protected the proofs of its predecessor. On four fresh panels the final player gained 39 guarantees and lost 76 against A+B, a net change of −37 with a paired 95% board interval of −59 to −16. It scored 39.75% against MCTS-100 versus 40.20% for A+B. Across the three prospective comparisons A+B now retains 2,078 of 2,079 entry guarantees. The one-pass player remains the default.

## Do independently supported conditions transfer?

[TRUST](results/trust/README.md) measured how often disabling one exception broke a newly won strategy. Of 1,929 leaves, 446 had support from at least two families of games and 36 from at least five. None reached ten. On the sealed examination the full tree gained 42 and lost 80 versus A+B. Requiring five families reduced those counts to one gain and three losses. Of the 42 full-tree gains, just one remained an advantage on reflection. A+B itself repeated only 335 of its 769 wins on the reflected positions.

Only history 102 passed two waves of qualification. A single exception supported by one training game explained 47 of its 52 qualification gains, 45 of them from uniformly random games. Across the six banks the adaptive player retained 769/769 and gained zero on 2,400 sealed boards. A+B retained 766/766 entry guarantees and gained three. The three were historical recoveries. Both scored 39.82% against MCTS-100. No default player changed. The next comparison should match how often exceptions change play and vary how many independent sources support them.

## What breaks when a board is reflected?

[SYMMETRY](results/symmetry/README.md) traced all 434 lost A+B wins from TRUST. In 301 cases, none of the available proposals at the first divergent decision offered the mirrored action. All 35,342 specialist opening disagreements involved unique top scores. The [offline viewer](results/symmetry/explorer.html) shows the 233 cases that diverged on the first move.

On new panels, keeping a single canonical frame produced perfect reflection consistency but lost 206 A+B guarantees. The secondary shared-score experiment raised verified wins from 735 to 1,124. It gained 568, including 321 that A+B could win in neither orientation, while losing 179. Its direct score improved from 40.34% to 47.11% against MCTS-100, and from 40.19% to 46.99% on three additional opponent streams. Decision CPU rose about 45%. A+B remains the preservation reference. The default is unchanged.
