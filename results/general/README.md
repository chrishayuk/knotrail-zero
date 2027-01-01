# One learner for more than one game

`src/general/` is a second, newer learner. It gets the rules of a game and nothing else, and plays itself. The same code learned Connect Four and Othello from nothing. The published players come from the older modules beside it, which have not changed.

**A later player beat the network without search, in a registered match: [53.98% over 4,096 games](official/README.md). A [second run of the training](again/README.md) scored 53.93%.** What follows on this page came before that. These are results from development, on openings that were used while the learner was being built.

## What it is given, and what it finds

It is given the rules, what stands on each cell, how a question can be put together, and the machinery that learns. It gets no check for a win or a block, no measurements of the board, no human games, no solver and no network.

1. **It looks for what never happens.** In Connect Four, from random games, it finds the three winning shapes. In Othello no shape is special, and it finds rules for stones that never change hands. In 20,000 other games those rules spoke of 326,380 stones, and none of them changed. That is evidence and not a proof.
2. **It plays itself.** A tree search, finished by random games, says which moves were worth trying.
3. **It grows patterns.** A pattern is another pattern and one question more: what stands on a cell, whether a shape would be completed there, how full the fullest shape is, whether a stone is there for good. Each one has a vote, and the votes of those that fit are added up.
4. **It keeps a new player only if that plays better without any search,** in about 2,000 games.
5. **It stores everything in Knotrail.** A pattern is a node that uses the node it grew from. A generation is a commit. Rejected players stay on branches of their own. A stopped loop goes on to the same commits.

There is no neural network. It is still machine learning with weighted sums.

## Connect Four, without search on either side

All on the same 1,024 games against ARENA Education's network, which plays its first choice.

| Player | Share of the points |
|---|---:|
| Zero III Direct | 39.31% [37.08, 41.53] |
| **The loop from nothing, generation 4** | **41.65% [39.25, 44.05]** |
| The same learner, taught by the searches of Zero Guided and not by its own games | 42.33% [40.13, 44.54] |

The difference between the first two is small, and they have not played each other. Only the games of the second are kept here. The loop was stopped after four generations to change the learner, not because of its score.

## Othello, without search for Zero

Generation 4 from nothing (the fifth was no better and was rejected), against a plain search that has learned nothing:

| Simulations of the opponent for each move | Share of the points |
|---|---:|
| 20 | 88.00% ± 3.22 |
| 100 | 74.00% ± 4.72 |

It has not played the earlier Othello players.

## What helped and what did not

With 57,000 positions from the searches of Zero Guided, one run each. The error is on positions from games that taught nothing.

| Change | Error |
|---|---:|
| Questions about what stands on a cell | 0.4152 |
| Also about completed shapes | 0.3705 |
| Also about how full shapes are | 0.3384 |
| Also about who can move to a cell and what kind of place it is | 0.3414, no help. Off unless asked for |
| Without that, but all votes set again together after every block of patterns | 0.3151 |

Against the network, learning to copy the search better did not help: a player with the last change scored 42.53%, as before. What helped was practice without search, where votes learn from who won. Looking for new patterns in those wins and losses did not.

The last one is in the source now. The two players here were made before it.

## Check it

```sh
cargo build --release --example zero
python3 results/general/check.py target/release/examples/zero
target/release/examples/zero against-search othello results/general/othello.mind 20 200 2 8
target/release/examples/zero against-search othello results/general/othello.mind 100 150 3 8
```

The first check recounts all games from their moves and plays each move of Zero again.

To run a loop from nothing with the learner as it is now:

```sh
target/release/examples/zero learn connect-four work/c4.knot 10 1 8 2000 300
target/release/examples/zero learn othello work/othello.knot 10 1 8 1000 200
target/release/examples/zero show connect-four work/c4.knot
```

The players here are from commit `ee18d4e9` with seed 1. The Connect Four loop also left out a list of openings that are kept for later matches, so it needs that list to come out the same. [match.py](match.py) is the program that played the network. It needs the network and local files that are not in this repository.

## Another game

Implement `Rules` in [mod.rs](../../src/general/mod.rs). Nothing else knows which game it is. Boards of any size, several kinds of piece and moves from one cell to another have a place in it, so that chess and Go can follow. Neither is written. The learner does not ask about the cell that a piece comes from yet, and random games to the end will teach little in chess.
