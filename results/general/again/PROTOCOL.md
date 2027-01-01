# Can the training be repeated?

Written and committed, with its openings and its player, before any game of it.

**The question.** `zero train` does the whole recipe with one command: two loops from nothing, long practice, the joining, and the last practice. Does a player that it makes from a new seed beat the network without search too?

**The player.** The last generation of the first finished run, whatever it is: `zero train connect-four FOLDER 11 12`, with the 256 reserved openings left out of its training. No other run of the command was finished, and no game of this player against the network or against an earlier published player was played before this was written.

**The games.** 2,048 new openings of eight random legal stones, each with both colours. None was met after eight stones in the [official match](../official/README.md) or in the [championship](../field/README.md). Nobody searches: each looks at the board once.

| Opponent | Games | Why |
|---|---:|---|
| ARENA Education's network | 4,096 | **The test** |
| The network with the check that wins at once, blocks, and does not open a winning square | 4,096 | How much the network's oversights are worth |
| The player of the official match | 4,096 | Which of the two Zeros is stronger |

**What counts.** The training has been repeated if the whole 95% range of the first score, over openings, is above 50%. If the range contains 50%, it is not shown. If the whole range is below, it has failed.

It is played once, and published whatever comes out. An independent referee recounts all games.
