# Zero against ARENA without search

Written and committed, with its openings, before the player was chosen.

**The question.** Does Zero, with no search, score more than half of the points against ARENA Education's network, with no search?

**No search** means that a player looks at the board once and plays the legal move that it likes best. Zero gets no check for a win or a block.

**The player.** It learned only from its own games, and its patterns and its history are in Knotrail. The player that is frozen here is read from that graph. Of the players that are ready, it is the one with the highest mean on the two sets of openings used in development. The match is played only if the whole 95% range of that mean, over 2,048 games, is above 50%.

**The openings.** 2,048 boards after eight random legal stones, [openings.txt](openings.txt). None is among the reserved openings, in any order of moves or in a mirror. None begins like an opening of a championship, belongs to a group that Foundation set aside, or was met after eight stones in a game of development against the network. Zero has practised from random positions in games with itself, so it can have met some of them there. Each is played twice, with the sides exchanged.

**The match.** 4,096 games against the network. Zero wins the match if the whole 95% range of its share of the points is above 50%. The range is over openings. It is played once. Whatever comes out is published.

**Two more events on the same openings,** which decide nothing:
- The same player against the network with a check added, which wins at once, blocks, and does not open a winning square. It says how much simple oversights of the network matter.
- Zero as it was before its long practice against the network.

All games are replayed by an independent referee.

## Added before the match, after the players were ready

Two players had the same mean, 52.6611%, and the rule above did not say what to do then. They are the two best players joined into one, and the same after practice of its own. The second is taken, since it won 55.0% of the points against the first in 1,992 games. On 2,048 more games of development, which chose nothing, it scored 52.12% [50.43, 53.82] against the network. No game on the openings of the match had been played when this was written.

Games of development that came after the draw met 28 of the 2,048 openings, by other orders of moves: [met.txt](met.txt). The openings stay as they were drawn. The result is also given without these 28, and the match is won only if the range is above 50% both ways.

The player is generation 3 of its history in Knotrail, commit `7d045f4009f8eb17df0d7e8656dd582def197baf1026a9997de65c8d459a3dc8`.
