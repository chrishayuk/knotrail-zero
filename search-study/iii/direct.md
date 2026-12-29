# Where 148 points went

All 512 Championship II six-move openings were played twice with colours
reversed. Direct scored 321 wins, 86 draws and 617 losses, or 364 points.
With perfect continuation the colour pairs would score one point each,
regardless of the starting value. That gives a deficit of **148 points**.
This is the distance from parity. The difference between the players'
scores is twice that.

For each decision the independent referee values a win as 1, draw as 0.5,
and loss as 0. A win to loss costs one point and either one-step drop costs
half a point. Reversals by the opponent return points. The signed changes
telescope to the final result, checked separately on each game. This
attributes changes of game value on the observed paths. It does not tell
us the score of a player with those decisions replaced.

| Stones already played | Zero cost | ARENA cost | Excess | Parity deficit, pp (paired 95% interval) |
|---|---:|---:|---:|---:|
| 6–11 | 268.5 | 221 | 47.5 | 4.64 (2.57 to 6.71) |
| 12–25 | 422.5 | 318.5 | 104 | 10.16 (7.63 to 12.68) |
| 26+ | 43 | 46.5 | −3.5 | −0.34 (−1.59 to 0.90) |
| All | 734 | 586 | **148** | **14.45 (12.10 to 16.81)** |

**The middle accounts for 70.3% of the net deficit.** There are no
decisions by either policy before stone six. [Phase costs](records/direct/cost.csv)

| Event | Zero | ARENA |
|---|---:|---:|
| Win → draw | 241 | 200 |
| Win → loss | 472 | 372 |
| Draw → loss | 283 | 228 |
| First error of a game | 332 | 247 |
| First move into a loss that never recovered | 353 | 143 |
| Opponent offered an improvement | 800 | 996 |
| Gave some or all back on the next move | 345 | 325 |
| Opponent restored a draw or win from a loss | 572 | 713 |
| Returned straight to losing | 248 | 218 |

First errors and last crossings answer different questions. An opening may
already be losing and stay that way. A game can have no downgrade or can
change hands repeatedly. In game 7, after zero-based sequence
`4042231244211311`, the referee reads `LLLLLWL`. Only the sixth column
wins. ARENA would pick it. Zero chose the third, lost the theoretical win,
and still won the game after later mistakes. This is why game results alone
can reward a poor decision. [Decisions](records/direct/errors.csv) ·
[Exact lines and first errors](records/direct/games.csv) · [Counts](records/direct/breakdown.csv)

## Comparing the policies on exactly the same positions

Replay each policy on both sides. Count occurrences as played. Restrict
accuracy to moves where outcomes differ among legal alternatives. All
22,905 observed actions were reproduced on 21,800 distinct prefixes. Every
value was checked against the following board or final outcome.

| Whose turn in the recorded game | Consequential | Zero correct | ARENA correct | Zero gap, pp |
|---|---:|---:|---:|---:|
| Zero | 4,453 | 77.63% | 83.58% | −5.95 |
| ARENA | 6,296 | 81.72% | 87.29% | −5.58 |
| Zero at 12–25 | 2,001 | 72.81% | 82.41% | −9.60 |
| ARENA at 12–25 | 3,045 | 77.64% | 86.40% | −8.77 |

The 0.79 percentage point gap on the public solver panel understates the
gap on both competitive distributions. The game also exposes the two
policies to different numbers of consequential decisions. These paths
depend on both players. Testing the alternative choice does not replay
its subsequent trajectory. Normal intervals cluster both games and all
their decisions by opening. [Paired accuracy](records/direct/cross.csv)

Run `python3 search-study/iii/direct.py` for offline arithmetic and referee
checks, or add `run` for full reproduction with the external prerequisites.
Keep [WDL](records/direct/wdl.txt) and [predictions](records/direct/policy.txt)
outside training and selection.
