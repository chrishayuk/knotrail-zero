# The training was repeated

`zero train` made a second player from the rules, from a new seed and with one command. Without search it scored **53.93% [52.79, 55.07]** in 4,096 games against ARENA Education's network: 2,090 won, 238 drawn, 1,768 lost. The player of the [official match](../official/README.md) scored 53.98% on other openings. The [rules](PROTOCOL.md), the openings and the player were committed before any of these games, and they were played once.

| On the same 2,048 new openings, both sides, no search | Games | Share of the points |
|---|---:|---:|
| **The new player against the network: the test** | 4,096 | **53.93% [52.79, 55.07]** |
| Against the network with a check added that wins at once, blocks, and does not open a winning square. Zero has no such check | 4,096 | 51.99% [50.86, 53.12] |
| Against the player of the official match | 4,096 | 49.50% [48.49, 50.51] |

The two Zeros could not be told apart.

## What this shows, and what it does not

- The recipe works from a second starting point, with nothing done by hand between its stages. It is one repeat, so it does not say how often the recipe works.
- It is still **two loops joined**. The command starts both, one after the other, lets each practise, joins them and practises again.
- The schedule was fixed from what had worked for the first player, which was chosen with games against this network on other openings. It is a little different: both loops have the same one.
- No stage of this run was chosen or changed by a game against the network. Each was accepted for beating the one before it.
- It is ARENA Education's network, not DeepMind's AlphaZero, and nothing here is about play with search.

## The run

32,953 patterns: 16,596 from one loop and 16,505 from the other, with the shared ones made one. All 14 generations of the two loops and both stages after the joining were accepted. It took 3 hours and 12 minutes with 12 threads on one Apple M3 Max that was doing other work too: [training.log](training.log). [player.knot](player.knot) is the Knotrail file with the patterns and the history.

The 256 openings that this project keeps in reserve were left out of its games. Their checksum is in `results/crossover/reserve.sha256`. They were the optional last argument:

```sh
target/release/examples/zero train connect-four work/course 11 12 RESERVED.txt
```

Without that list the command makes a slightly different player.

## Check it

```sh
cargo build --release --example zero
python3 results/general/again/check.py target/release/examples/zero
target/release/examples/zero export connect-four results/general/again/player.knot work/player.mind
cmp work/player.mind results/general/again/player.mind
```

This recounts all 12,288 games and plays 161,674 moves of the two Zeros again. With the network installed, adding `network` asks it for its 38,056 moves of the test. All were the same.

## Every version of it

[curve.txt](curve.txt) has the score of all 17 versions in this training against the network, without search on either side: the version, its games, its score and the 95% range. They go from 42.38% and 44.41% after the first lessons to 53.93%. All played the openings of the match. Only the last line is the registered match. The others were played afterwards, to see the curve, and no choice depended on them.

The histories `loop-1.knot` and `loop-2.knot` are made by the training command, and hold every version:

```sh
target/release/examples/zero export connect-four work/course/loop-1.knot work/generation-3.mind 3
```

`examples/training.rs` plays the games of a generation again and writes the lessons it learned from. For the first two generations of the first loop it gives 193,037 and 219,502 lessons, as in [training.log](training.log).
