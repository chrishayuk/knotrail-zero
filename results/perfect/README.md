# Towards a perfect Connect Four player: where it stands

**Paused on 2027-01-01, to come back to.** This is research in progress on a branch. Nothing here is part of the published players.

Connect Four is solved: the first player wins with best play. The aim is a Zero player that moves first, looks at the board once, and wins against every defence. That would be a proof and not a score.

**This player was taught by a solver.** The published players never saw a solved position. This one is separate from them and must not be mixed up with them.

## The result so far

`player.mind` is the best player, from round 8. It began as the [official player](../general/official/README.md) and has 54,470 patterns.

| | Official player | This player |
|---|---:|---:|
| Gives the win away against a defender who replies at random, 3,000 games | 31.7% | **0 games** |
| Gives the win away against a stubborn defender, 3,000 games | 50.1% | **7.7%** |
| Keeps the best result on 6,705 solved boards it never trained on | 91.65% | 91.11% |
| Against ARENA's network, no search on either side, 512 games | 54.0% | 54.5% |

The stubborn defender makes two random replies and then always the reply that loses slowest. The test against it shares boards with the lessons, so it measures progress on Zero's own games and not how well that carries over. The solved boards and ARENA are the check on that. 512 games cannot tell 54.0% from 54.5%.

It is not perfect. One mistake at its seventh move costs 64 of the 231 games it still gives away.

## How it was taught

1. Zero moves first, and every reply is tried. Pascal Pons's solver checks each of Zero's moves.
2. Each board becomes a lesson that asks one thing: stop choosing the moves that give the win away. A board that is played well asks for no change.
3. Zero's own learner (`src/general/grow.rs`) grows new patterns from those lessons. The votes of the patterns it already had are left alone.
4. A round is kept only if the player then gives away fewer wins.

Rounds 1 to 5 took their boards from every reply through Zero's ninth move. Rounds 6 to 11 took them from 12,000 whole games a round against a defender who resists as long as possible.

What mattered along the way:

- **Early boards count for more.** A mistake at the second move loses everything under it, so its lesson is repeated 27 times.
- **Leaving the old votes alone kept general play.** Fitting every vote again to the solver's boards cost points against ARENA.
- **Smaller steps.** With the usual step, new patterns fitted the lesson boards and nothing else, and the learner rejected them.
- **A count of wrong boards misleads.** Mending an early mistake opens every board under it, so the count can rise while the player gets better. The measure used is how often a defender is handed the win back.
- **A random defender hides the weakness.** It loses quickly and rarely reaches the long games.

## Where it stalled

After round 8 three more rounds changed nothing: 7.7%, 7.8% and 8.3% against the stubborn defender.

The mistakes that are left are strategic. On the boards of round 4 it never missed a win one move away. It was wrong on 0.07% of boards where the win was 2 to 4 of its moves away, and on 1.7% where it was 12 or more. It was wrong most often where only one column keeps the win.

Three additions were tried on the same lessons, one run each. The error is on boards held back from teaching.

| Addition | Error | What happened |
|---|---:|---|
| None | 0.1287 | |
| Questions about odd and even rows and who can move where (tried at round 6) | no change | The learner hardly chose them |
| Ideas: patterns with large votes become one thing to ask about | 0.1289 | 25 of 1,424 new patterns asked about one |
| Six ideas written by hand about winning squares on odd and even rows, counted over all empty squares | 0.1273 | 32 of 2,840 asked about one. Too small to call real |

In all of them the error on the lesson boards kept falling, and the error on boards held back stayed near 0.128. The learner can fit any deep board it is shown, but what it learns does not carry to the next one. A move's score is a sum of votes. Long-range Connect Four seems to need reasoning about how several threats work together over many moves.

The ideas are in `src/general/ideas.rs`, with tests. They change nothing for a player that has none, and the published players play as before. They have not earned a place yet, and a player with ideas cannot be stored in the Knotrail graph yet.

## To come back to

1. **Let it memorise its own tree.** Drop the check on boards held back and count how many patterns it takes to hold the win against every defence. That could be a real proof, but it is nearer an opening book written as patterns than learning.
2. **One move of lookahead.** Probably a large gain. It is no longer "no search".
3. **A fast check of every reply to the end of the game.** The check in Python reached move 11 (714,054 boards) in six minutes, and grows about 2.6 times a move. A proof needs it in Rust.
4. **Many more solved boards from ordinary games,** to find out whether the limit is the lessons or what a sum of votes can say.
5. **The reserved openings.** Trying every reply from the empty board passes through 2 boards of the 256 reserved openings. They were left out, so a proof would have holes there until that is decided.

## The files

| File | What it is |
|---|---|
| `player.mind` | The player of round 8 |
| `climb.py` | Every reply through a given move, with the solver checking Zero |
| `deep.py` | Whole games against the random and the stubborn defender, and the games that lessons come from |
| `exam.py` | The 6,705 solved boards |
| `run.sh` | The rounds, as last run |
| `../../examples/perfect.rs` | Makes lessons from solved boards and hands them to Zero's learner. Also turns patterns into ideas |
| `logs/` | What each run printed |

The scripts are as they were run, and are not a one-command reproduction. They read from `work/`, which is not in the repository: the solver and its opening book (`work/crossover/pons`, `7x6.book`), the solved boards (`work/arena/exam.txt`), the reserved openings, and the boards of each round. ARENA games were played with `results/general/official/match.py`.
