# Is the limit the lessons, or a sum of votes?

Written and committed before any votes were fitted to these positions. A pilot of 40,000 games had been made, only to see how long it takes and how many open positions it gives. This is a diagnosis. Positions are generated and solved for it, all fitted votes are thrown away, and nothing here goes into a player.

## The question

Zero scores a move by adding up the votes of the patterns that fit it. In [the diagnosis](../diagnose/README.md), votes fitted to solved positions put some of its mistakes right, and each doubling of the positions helped a little more. Either it needs more solved positions, or a sum of votes cannot say much more.

## Positions

- Games begin after eight random stones. Each side is one of four existing players (`official/player.mind`, `official/before.mind`, `again/player.mind`, `connect-four.mind`), drawn by lot, and makes a random move in 0, 5 or 20% of its turns. Up to eight positions are drawn from each game.
- The solver is Pascal Pons', checked first on all 6,705 published answers. Only **open** positions are used, where at least one legal move makes the value worse.
- A position and its mirror image are one position. Each is used once.
- **The split is by opening:** 85% to learn from, 5% for development, 10% held out. A position that is reached from two parts belongs to the one further from learning.
- **Left out everywhere:** the 256 reserved openings, the 6,705 published positions, the 742 of the older exam, and all open positions of the recorded games. Openings of the recorded games are not played.

## Arms

Both keep the 27,430 patterns of the official player and change only votes.

- **A:** one vote for each pattern, as now.
- **B:** separate votes for each of five stages: 8-10, 11-14, 15-18, 19-24, and 25 or more stones. Each stage begins at the votes of A at the same size and is held near them as strongly as development says. A stage that gains nothing in development keeps the votes of A. So B can only be worse than A by chance.

**Sizes:** 105,000 positions, doubled up to 3,360,000, or as far as there are positions. Each size contains the ones before it. At every size the number of passes, the rate and the hold are tuned on the development part, one step at a time for as long as it helps. Above a million positions at most 12 passes are tried.

## What is reported

The share of open positions where the chosen move keeps the value, for the player, A and B:

1. **Held out:** new openings from the same source. This one decides.
2. **Records:** the 133,662 open positions of real games from the diagnosis. Nothing is learned from them or tuned on them. They show whether the answer also holds in real games.
3. Both by stones on the board, in the five stages.
4. How well each fit keeps the positions that it was fitted to, and the same with no hold. **Neither is a ceiling.**
5. Once, after all choices are made, at the largest size: the 6,705 published positions, for reporting only.

Intervals are 95%, from drawing whole openings again. Differences are taken on the same positions.

## Rules

For an arm, the **last step** is the gain from the last doubling, on the held-out part.

| Finding for an arm | If |
|---|---|
| Still climbing | The last step is at least 0.20 points and its interval is above 0 |
| Flat | The last step is under 0.10 points and its interval is below 0.20 |
| Slowing | Anything else |

**B is better** if at the largest size it is at least 0.50 points above A and the interval is above 0.

| Result | Reading |
|---|---|
| A still climbing | The limit is the lessons, at least up to here |
| A flat, and B climbing or better | Votes need to depend on the stage |
| Both flat, B not better | How patterns combine comes next, before any new questions |
| A slowing | Not settled. The size of the steps is given, and how many more doublings they would need |

A climbing and B better can both be true, and then both are said. Even if A climbs, a small step may make lessons alone a hopeless way to perfect play. So the write-up also says what share of the mistakes the whole range of sizes removes.

## What comes next, whatever the finding

*Added in a second commit, while the positions were being made and before any votes were fitted.* The prediction below is "slowing", and the rules above call that not settled. So what to do next has a rule of its own:

- Take the better of A and B at the largest size, on the held-out part.
- If it still makes **more than half** of the player's mistakes, the next study is how patterns combine, using the same patterns.
- If it makes **half or fewer**, the next study is how Zero can get answers that good from its own play, without the solver.
- The same share is reported on the recorded games. If the two disagree, the write-up says so and stops for a decision.

Two flat arms do not prove that the sum is the limit. The patterns could be. And if more lessons help, that is no reason to teach a player with the solver: its answers stay out of training.

## Predictions

| | Prediction |
|---|---:|
| The player, held out | 86% |
| A with 105,000 positions, held out | 88.5% |
| A with the most positions, held out | 90.5% |
| A with the most positions, records | 92.0% |
| The last step of A | 0.20 |
| B over A at the most positions | +0.7 |
| B over A at 105,000 | +0.1 |
| A with no hold, the most positions, on those it was fitted to | 92% |
| The stage where A gains most over the player | 11-14 stones |
| The published positions: A with the most | 93% |

Findings expected: A slowing, B better.

## Limits known now

- The patterns were grown in self-play, without a solver. Another set of the same kind of patterns might do better.
- "Held out" means other openings from the same source, and some of those differ from a learned one by a single stone.
- There are no positions with fewer than eight stones.
- The fit makes one right move likely. It does not count mistakes directly.
