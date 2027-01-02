# Where Zero goes wrong

**Zero's mistakes are long-range ones, and new votes fitted to about 105,000 solved positions mend few of them.** Taught by a perfect solver, the same patterns kept the value in 90.4% of its open decisions instead of 88.6%. Votes that put most of its mistakes right exist, but at this number of positions what they learn mostly does not carry over to other games. Whether the next gain has to come from more solved positions, from other patterns, or from another way of combining them is **an open question**, and these results do not settle it.

The [rules, groups and predictions](PROTOCOL.md) were committed before any of these games was solved. No games were played and no player was trained. Votes were fitted to the solver's answers as a test, and thrown away. What was added after the first results is marked *added*.

## How often it goes wrong

The player is the one of the official match, without search. All games begin after eight random stones.

| Opponent | Games | Zero makes a mistake | The opponent does |
|---|---:|---:|---:|
| Network, official match | 4,096 | 32.0% [30.3, 33.4] | 34.8% [33.3, 36.4] |
| Network with a check added | 4,096 | 32.5% [30.9, 34.1] | 33.9% [32.3, 35.5] |
| Network, championship | 2,048 | 36.0% [33.7, 38.4] | 38.2% [35.7, 40.6] |
| Zero III | 2,048 | 35.1% [32.8, 37.4] | 45.5% [43.0, 48.0] |
| Zero I | 2,048 | 35.9% [33.5, 38.3] | 53.4% [51.1, 55.8] |

- **In about two games of three it makes no mistake at all.** In the official match that is 2,787 of 4,096.
- **Many games are decided by the random opening.** Of the 1,773 games that it lost in the match, 1,157 were lost before its first move and it made no mistake in them. In 400 it began with a win or a draw and lost. A share of the points against an opponent hides this.
- The middle first mistake is stone 14 in the match, and half of them are between 11 and 18.
- Of the first mistakes in the match, 50.5% turn a win into a loss, 26.2% a win into a draw, and 23.3% a draw into a loss.

## How often it keeps the value

A decision is open if some legal move is a mistake.

| | Open decisions | Keeps the value | A random move |
|---|---:|---:|---:|
| Zero, each time it was there | 66,116 | 88.14% [87.67, 88.55] | 45.57% |
| Zero, distinct positions | 43,503 | **88.62%** | 46.12% |
| Zero before its long practice, distinct | 14,739 | 82.11% | 45.50% |
| The network, distinct | 57,651 | 88.37% | 45.31% |
| **The 742 solved positions of the older exam** | 742 | **89.62%** | 38.25% |

Each player met its own positions, so these rows are not a contest. Zero met **none** of the 742 in these games, and only 2 of them were met by anybody. It is at its worst with 11 to 14 stones on the board, where it keeps the value in 81% of open positions. From 32 stones on it is at 99%.

## What kind of mistakes

4,832 first mistakes, at 2,879 distinct positions.

| Group | In games | Distinct positions |
|---|---:|---:|
| Missed tactic, the end within four stones of the winner | 9.3% | 10.2% |
| Opening choice, stones 9 to 13 | 46.5% | 40.5% |
| Parity and zugzwang | 40.1% | 44.7% |
| Other long-range | 4.2% | 4.6% |

- **It never missed a win at once, and never allowed one that it could have prevented.** This holds for all 4,949 distinct mistakes, not only the first ones. *Added.*
- **The group "parity and zugzwang" does not say why.** It was defined by how best play ends: the winning stone lies on one that the loser was made to play. *Added:* where Zero chose rightly and the end was as far away, best play ends like that in 90.3% of 3,293 positions. For mistakes that lose a win in the same part of the game it is 89.7%. That is how long games of Connect Four end, right or wrong. So read the last three groups as one: **about 90% are long-range**, and these results do not show that parity is the special trouble.

## Can its patterns say the right move?

| Distinct first mistakes | Number | Put right, held out | Put right, included | A random move | Proved beyond its patterns |
|---|---:|---:|---:|---:|---:|
| Missed tactic | 293 | 51.2% | 91.1% | 32.8% | 0 |
| Opening choice | 1,167 | 37.7% | 79.4% | 22.9% | 0 |
| Parity and zugzwang | 1,288 | 36.1% | 79.4% | 28.8% | 0 |
| Other long-range | 131 | 39.7% | 84.0% | 29.4% | 0 |

By the rules that were committed:

- **Missed tactics are badly weighted,** by the narrowest margin: 150 of 293, where more than half was needed. It could as well have gone the other way.
- **All the others can be said, but do not carry over.**

**How it was tested.** The 27,430 patterns stay, and their votes are fitted to the solver's answers on all 133,662 distinct open positions of both records. *Included* asks about the same positions. *Held out* asks about openings that the fit never saw.

- **In no mistake do the right moves fit the same patterns as the wrong one.** So no single mistake is proved to be out of reach.
- **Mending breaks other things.** At Zero's 43,503 open decisions the held-out votes put 1,937 mistakes right and made 1,183 new ones: 88.62% became 90.36%. That is about 15% fewer mistakes.
- **It is not just learning by heart.** With the answers mixed up between moves, the same fit reached 60%, and a random move 46%. With the real answers it reached 98%.
- **A longer fit does not help.** *Added:* ten times longer gave 90.40% on the held-out part, against 90.45%.
- **More positions help a little.** *Added:* from 6,532 positions to 105,551, each doubling added 0.4 to 0.7 points, and the last one 0.46: 88.26, 88.63, 89.31, 89.99, 90.45%. The curve had not flattened at the largest size, which is not many positions for 27,430 votes.
- **Where it would level off is not known.** *Corrected:* an earlier version of this page said that these patterns can hold between 90.5% and 93.5%. That was wrong. The 93.5% is how well one fit kept its own 105,551 positions while its votes were held near the player's (`hold` 0.0003). With no hold and more steps, the same patterns keep 97.6% of all 133,662 positions that they were fitted to. Neither number says what they would reach on unseen positions.

What this does not show: that no other way of fitting would do better, where more positions would lead, or which patterns are missing, if any are. *Corrected:* an earlier version said that it speaks for another kind of question. An [earlier study](https://github.com/chrishayuk/knotrail-zero/tree/research/solver-taught/results/perfect) is evidence against taking that for granted. It taught Zero from a solver and tried three additions, one run each:

| Addition | What happened |
|---|---|
| Questions about odd and even rows, and who can move where | No change. The learner hardly chose them |
| Patterns with large votes turned into ideas to ask about | No gain |
| Six ideas written by hand about winning squares | A gain too small to call real |

That study suspected that the limit may be that a move's score is a sum of votes, and named many more solved boards as the way to find out. The [protocol](PROTOCOL.md) says that a finding of "can be said, but does not carry over" speaks for other patterns. It is left as it was committed, but that reading was too strong: too few positions would give the same finding.

## The predictions

| | Predicted | Found |
|---|---:|---:|
| Games against the network with a mistake by Zero | 85% | **32%** |
| The same for the network | 88% | **35%** |
| Middle turn of Zero's first mistake | 15 | 14 |
| Win to loss / win to draw / draw to loss | 50 / 25 / 25% | 51 / 26 / 23% |
| Keeps the value, distinct open decisions | 80% | **88.6%** |
| On the 742 | 81% | **89.6%** |
| Of the 742, met by Zero | under 10 | 0 |
| Tactic / opening / parity / other | 30 / 30 / 25 / 15% | **9 / 47 / 40 / 4%** |
| Proved beyond its patterns | under 1% | 0 |
| First mistakes put right, held out | 35% | 38.5% |
| The same, included | 90% | 80.8% |
| Held-out votes at all open decisions | 84% | 90.4% |

Zero was much better than predicted, and much better at tactics. The findings expected for each kind came out, tactics only just. Some lines of the earlier study on a branch had been seen when the predictions were written, but not its scores.

## The measure to propose

**The share of the 6,705 published solved positions where the player keeps the value, without search.** ARENA Education published them with exact answers, and every one is open.

| Player | Keeps the value | 2 to 8 stones | 9 to 16 | 17 to 24 | 25 to 36 |
|---|---:|---:|---:|---:|---:|
| A random move | 35.71% | | | | |
| Zero before its long practice | 88.32% ± 0.77 | 74.6% | 86.3% | 92.0% | 94.7% |
| **Zero, official match** | **91.65% ± 0.66** | 85.1% | 88.4% | 93.6% | 96.1% |
| Zero, the repeat | 91.53% ± 0.67 | 84.8% | 88.6% | 93.7% | 95.8% |

- It needs no opponent, counts every mistake, and takes seconds. The positions are fixed, and no player chose them.
- It is easier to read turned round: Zero makes **8.35 mistakes in 100**, and perfect play makes none.
- The two Zeros that could not be told apart in 4,096 games cannot be told apart here either, and the one from before the long practice is clearly behind.
- Differences under about one point are not to be trusted from it alone.
- 100% would be perfect play on these positions. It would not prove perfect play everywhere.
- **It is for reporting only.** It must never be used for training, for tuning or for choosing players. Keep other solved positions for development.
- **It is not the whole story.** The solver-taught player of the earlier study scores a little lower on it, 91.11%, and yet gives the win away against a stubborn defender in 7.7% of games instead of 50.1%. That test shares boards with its lessons, so it is not a fair contest either.

## Check it

This needs the solver and the published positions in `work/crossover`, see [how to get them](../crossover/methods.md).

```sh
cargo build --release --example zero --example diagnose
mkdir -p work/diagnose
python3 results/diagnose/solve.py
python3 results/diagnose/analyse.py
P=results/general/official/player.mind
target/release/examples/diagnose exam $P work/diagnose/exam.txt
target/release/examples/diagnose probe $P work/diagnose/ask.txt work/diagnose/probe.txt
target/release/examples/diagnose more $P work/diagnose/ask.txt
python3 results/diagnose/report.py
python3 results/diagnose/control.py
python3 results/diagnose/measure.py target/release/examples/zero $P
```

It takes about ten minutes. The solver agreed with all 6,705 published answers, and the values of all 469,246 decisions agree with those of the positions after them. All first mistakes of Zero are in [mistakes.csv.gz](mistakes.csv.gz), all numbers in [summary.json](summary.json), and what the programs printed in [logs](logs).
