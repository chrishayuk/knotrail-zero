# Zero beats the network without search

Zero scored **53.98% [52.87, 55.09]** in 4,096 games against ARENA Education's network, with no search on either side. It won 2,099 games, drew 224 and lost 1,773. The [rules](PROTOCOL.md) and the openings were committed before the player was chosen, and the match was played once.

| On the same 2,048 openings, both sides | Games | Zero's share of the points |
|---|---:|---:|
| **Zero against the network: the match** | 4,096 | **53.98% [52.87, 55.09]** |
| Without the 28 openings met in later development games | 4,040 | 53.95% [52.83, 55.07] |
| Against the network with a check added that wins at once, blocks, and does not open a winning square. Zero has no such check | 4,096 | 51.71% [50.61, 52.80] |
| Zero before its long practice | 4,096 | 43.18% [41.98, 44.37] |

It is ARENA Education's network, not DeepMind's AlphaZero. This says nothing about play with search, where the network searches too.

## What the player is

27,430 patterns. Each asks a few questions about the board near a move, such as whether a shape would be completed there, or how full their fullest shape is just above. Each has a vote. The move with the highest sum is played. There is no neural network, no table of scores and no search. It is still machine learning with weighted sums.

It was given the rules, what stands on each cell, the kinds of question, and the machinery that learns. It got no check for a win or a block, no human games, no solver and nothing from the network. It found the three winning shapes in its own random games.

Knotrail holds the patterns, what each one grew from, and the generations: [player.knot](player.knot). Zero's Rust code reads them from there and adds up the votes. The patterns have been read back from it and are the same, bit for bit.

## How it learned

1. Two loops started from nothing, with the same learner and other seeds. Each played itself, learned from its own search, and grew patterns.
2. The player of each then practised without search, against earlier versions of itself. Only who won taught it. That was about 32 million games for one and 20 million for the other.
3. The two were joined into one. Shared patterns became one and the votes were added.
4. The joined player practised for 7.4 million games more.

So it is **two runs joined**, and not one loop from beginning to end. The practice and the joining were separate steps, started by hand. In the history the whole of that is one step, from generation 2 of the first loop to generation 3. The second loop practised in every generation as well.

Steps were chosen by games against this network on other openings, where many players were tried. Nothing from those games went into a player, but they decided which one to go on with. That is why the match has its own openings.

## Check it

```sh
cargo build --release --example zero
python3 results/general/official/check.py target/release/examples/zero
target/release/examples/zero export connect-four results/general/official/player.knot work/player.mind
cmp work/player.mind results/general/official/player.mind
target/release/examples/zero show connect-four results/general/official/player.knot
```

The first check recounts all 12,288 games from their moves and plays Zero's 117,889 moves again. With the network installed, adding `network` asks it for its 77,439 moves in the match again. All were the same. The logs of the training are in [history](history).

## Train another one

One command now does the whole of this, from the rules to a player: two loops, the long practice, the joining and the last practice. Every stage is a generation in Knotrail, and a run that was stopped goes on with the stage it was in. The same seed gives the same player, whatever the number of threads.

```sh
target/release/examples/zero train connect-four work/course 11 12
target/release/examples/zero export connect-four work/course/player.knot work/player.mind
```

11 is the seed and 12 the number of threads. It takes hours. This is the same recipe with one schedule for both loops, so it does not give the player of the match again. That player can be read, checked and played, but its own training has not been repeated step by step. The first finished run of the command made a new player that scored [53.93% against the network](../again/README.md), on new openings.
