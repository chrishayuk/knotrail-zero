# Where does Zero go wrong?

Written and committed before the solver has seen any of these games. No new games and no training. The solver is used for diagnosis only, and nothing here goes into a player.

## What is looked at

**The player** is the one of [the official match](../general/official/README.md), which is also `zero` in [the championship without search](../general/field/README.md). Two sets of its games: 8,192 from the official record and 6,144 from the championship. Every game begins after eight random stones, and those stones are nobody's mistake. The 4,096 games of the player before its long practice, and the moves of its opponents, are given beside it and decide nothing.

**The solver** is Pascal Pons' exact solver at revision `d6ba50d8`, with its opening book. It is trusted only if it agrees with all 6,705 published answers of ARENA Education's examination, and if the value of every position in the games equals what its solved successors say.

## Words

- The **value** of a position is win, draw or loss for the player to move, with best play by both.
- A move **keeps** the value if the position after it is worth the same to that player. Any other move is a **mistake**, and costs win to draw, win to loss, or draw to loss.
- A decision is **open** if at least one legal move is a mistake. Only there can a player fail.
- The **turn** of a mistake is the number of the stone, from 1. The first stone that a player chooses is the 9th.
- Two positions are the same if one is the other or its mirror image.

## What is reported

1. For each side and each opponent: games with a first mistake, games with none, its turn, and its cost.
2. How often the player keeps the value: at all decisions and at open ones, counted for each time it was there and for each distinct position. Also what a random legal move would keep.
3. The same player on the 742 solved positions of the older exam (`exam::questions`, 2,000 wanted, the open ones), and how many of them it reached in these games.

## Groups of first mistakes

Each first mistake goes into the first group that fits. Distances are from the solver's exact scores.

1. **Missed tactic.** A forced win is near: either the player had a win that ends with its fourth stone from here or sooner, or its move lets the opponent win with their fourth stone or sooner. Three parts are counted apart: a win at once that was not taken; a win at once for the opponent that was allowed; the rest. Limits of two, three and five stones are given too.
2. **Opening choice.** Not a tactic, and the mistake is stone 9 to 13.
3. **Parity and zugzwang.** Neither, and the play that proves the mistake ends in one. Both sides play best by exact score, which wins as soon and loses as late as possible. For a move from win to draw this is the line after the best move, and otherwise the line after the move played. It counts if the winning stone lies on top of the stone that the loser has just been made to play. Of equal moves the one nearest the middle is played; the count is repeated with the one farthest away.
4. **Other long-range mistakes.** All that is left.

## Can its patterns say the right move?

The player adds up the votes of the patterns that fit a move. Its 27,430 patterns are kept as they are, and the question is whether other votes would do. There are two tests, and no vote of either is kept or ever plays.

**A. Proof without fitting.** A mistake cannot be put right by any votes if every move that keeps the value fits exactly the same patterns as the move that was played.

**B. A probe.** Votes for the same patterns are fitted to the solver's answers, on all distinct open positions of both records, whoever was to move. It begins at the player's own votes. It is fitted in two ways:
- *Included*: on all positions, and asked about the same ones.
- *Held out*: five times, each time without all positions from a fifth of the openings, and asked about those. A position that also occurs in the other part is taken out of it.

Two checks go with it. The same probe is fitted to answers that are mixed up between moves, to see how much it can simply memorise. And all positions that the player has right are asked too, since a probe that repairs by breaking others shows nothing.

For each group, over distinct first mistakes:

| Finding | If |
|---|---|
| **Badly weighted** | The held-out probe puts more than half of them right, and over all held-out open decisions it keeps the value more often than the player |
| **Cannot be said** | The included probe still has more than half of them wrong |
| **Can be said, but does not carry over** | Neither. The patterns can hold these answers one by one, but not as something that also holds elsewhere. That speaks for other patterns |

The share that a random move would put right is given beside each number. A probe that fails shows that this fit did not find such votes. Only test A is a proof.

## Predictions

| | Prediction |
|---|---:|
| Games against the network in which Zero makes a mistake | 85% |
| The same for the network | 88% |
| Middle turn of Zero's first mistake | 15 |
| First mistakes: win to loss / win to draw / draw to loss | 50% / 25% / 25% |
| Open decisions at which Zero keeps the value, distinct positions | 80% |
| The same on the 742 positions | 81% |
| Of the 742, met in these games | under 10 |
| First mistakes: tactic / opening / parity / other | 30% / 30% / 25% / 15% |
| Mistakes that test A proves beyond its patterns | under 1% |
| First mistakes that the held-out probe puts right | 35% |
| The same, included probe | 90% |
| Held-out probe at all open decisions of Zero | 84% |

Findings expected: tactics are badly weighted; opening choices and parity can be said but do not carry over.

## The measure to propose

It is chosen after the results. It must not depend on an opponent, must count every mistake and not only the first, must use fixed distinct positions that the player did not choose, must be at 100% only for perfect play on them, and must take minutes.
