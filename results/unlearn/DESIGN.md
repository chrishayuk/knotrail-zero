# Can Zero unlearn a lesson exactly, and for less than training again?

**Status: approved for the small course only, after the diagnosis of where Zero goes wrong. The full course is not approved. Nothing here has been run.** Times marked *estimated* are added up from [training.log](../general/again/training.log), a run of 11,504 seconds on a machine that was doing other work too.

## What the code says before any test

1. **Knotrail does not hold the training yet.** A history keeps the patterns of each generation as a commit. It does not keep the lessons, the games or the steps between, so there is nothing to withdraw a lesson from. Arm A has to be built first.
2. **Taking a lesson out moves all the others.** The learner draws its samples, its shuffles and the mirror image of each lesson by position in the list, and the number of steps follows from the length. One lesson fewer changes all of these, for a reason that has nothing to do with what the lesson taught. So a withdrawn lesson must leave an empty place. Practice games have this already: each has its own random numbers, and the sum is divided by a fixed number.
3. **Votes are set together.** One step of `settle` or of practice moves every vote, and the next step starts from there. After the first step that used a lesson, every later step of that loop is different.
4. **Search lessons all come early.** They are made in generations 0 to 2 of each loop. About 80% of the recorded time comes after the last of them has been used, in practice without search. So no search lesson is late in the whole training. Only practice games are.
5. **The two loops do not touch until they are joined.** A change in one leaves the other as it was.

## The three arms

| Arm | What it does |
|---|---|
| **A. Withdraw** | The training is a Knotrail compute session. The lesson is an observation. `withdraw` it, and let Knotrail run what depends on it. |
| **B. From scratch** | The ordinary program, same seed and schedule, with the same place empty from the start. Shares no stored state with A. |
| **C. Replay** | The ordinary program from the last checkpoint before the first use of the lesson. Given in two forms: C1 redoes all that came later in time; C2 also keeps the other loop, as any careful person would. |

**What may be claimed.** If A and B agree, A gives what training with that place empty would have given. It does not give what training would have been if the lesson had never existed: the empty place still counts in the length of the list, in the draws and in the number of steps.

C2 is the one to beat, and every result is reported against it. Beating only B or C1 shows that checkpoints are useful, not that Knotrail is.

C2 is run with the checkpoints that exist today (one for each stage) and with one every 50 steps. The bytes that A and C keep are reported next to their times.

**How A is built.** One operation for each group of games, each round of growing, each step of `settle` and of practice, each choice of the best revision, `calm`, the acceptance and the join. A step holds the votes and both running averages of the optimiser. Uses are declared to depend on values, so that an equal result stops the work there. The arithmetic is the learner's own code, called from the operations, and not a second version of it. It uses Knotrail 0.11.0; a move to 0.12 comes later and is tested apart.

## Lessons to withdraw

A search lesson is one position with its search shares. A practice lesson is one pair of games from one opening. They are drawn by a seed that is committed first, from those with more than one legal move.

| Group | From | How many |
|---|---|---:|
| Early | games of generation 0, loop 1 | 3 |
| Middle, search | games of generation 2, loop 1 | 3 |
| Middle, practice | loop 2, second stage of long practice, near the middle | 3 |
| Late | last stage after joining, steps 100, 200 and 290 of 300 | 3 |
| Held out | generation 2, loop 1, a game that only judges and does not teach | 3 |

The last group is added because it is the one place where stopping at an equal result may save real work.

## Self-play: two separate tests

- **Fixed.** All recorded search games stay, also those that the changed player would not have played. It asks: what would it have learned from the same games without this lesson?
- **Regenerated.** Search games of later generations are played again by the changed player. It asks: what would have happened without this lesson?

A and B follow the same rule in each test, and the results are never put together.

- Only lessons of generations 0 and 1 have later search games. For every other group the two tests are the same, and are run once and reported as such.
- **Practice games are always played again.** Each step learns from games of the votes that it has just set. To hold them fixed would be another learning rule, not this one.

## What passes

For each lesson, and each test:

1. The learned state of A and B is equal bit for bit: patterns, parents, questions, votes and the decisions to accept. This is compared at the end of every stage, and for the last state.
2. They choose the same move, with the same scores, on a fixed set of 10,000 positions. Its checksum is committed first, and it has none of the reserved positions.

Any difference is a failure of that lesson. It is reported with the first stage and step where it appears. Nothing is rounded and no tolerance is added. A repair needs a new registration, and the failed result stays.

**Checks that must hold first, or the test says nothing:**

- With empty places possible but none used, seed 11 gives the published player, `results/general/again/player.mind`, byte for byte. This goes for the ordinary program and for the session.
- B run twice gives the same bits, also with another number of threads.
- Withdrawing a teaching lesson does change the learned state. If it does not, that is reported and the lesson does not count as a pass.
- With one dependency removed on purpose, the comparison of A and B fails.
- `reinstate` brings back the original state bit for bit.

## What is measured

For A, B and both forms of C: operations run again and their share, steps, games played again, wall time, processor time, peak memory, and bytes on disk. Also the cost of recording the session in the first place, since A pays it even if nothing is ever withdrawn. Arms run alone on the machine, in an order drawn by lot. Measured and estimated numbers go in separate tables.

## Predictions, to be committed before running

Share of the full training that has to be done again. All *estimated*.

| Group | A | C2, a checkpoint for each stage | C1, same checkpoints |
|---|---:|---:|---:|
| Early | 60% | 60% | 100% |
| Middle, search | 56% | 56% | 96% |
| Middle, practice | 36% | 39% | 39% |
| Late, steps 100 / 200 / 290 | 6% / 3% / 0.3% | 9% | 9% |
| Held out | 51% | 56% | 96% |

1. A and B are identical for every lesson. If not, the likeliest cause is a dependency that was not declared.
2. **A does not beat C2 by more than 10% in time once C2 has a checkpoint every 50 steps**, except perhaps for held-out lessons.
3. For a teaching lesson, hardly any work is saved after the first step that used it, apart from the other loop.
4. In the regenerated test, an early lesson changes nearly all later search games.
5. Recording costs more disk than C. How much more is not known.

If 2 and 3 hold, the plain result is: **Zero can unlearn exactly, but with this learner Knotrail saves little over good checkpoints.** Then the learner would have to change for unlearning to be cheap, for example to more loops that learn apart, each from its own lessons. That is another study.

This test does not repair forgetting. It can show which lessons or stages a later loss depends on.

## Order of work

1. Empty places in the learner, and the check against the published player.
2. The session, on a small course. All 15 lessons, all arms, both tests. **Stop here and report.**
3. The full course is **not approved**. It would be asked for again only if the small one shows something that a checkpoint cannot do. B alone would take about 3.2 hours for each lesson there. *Estimated.*

The size of the small course is fixed and committed before its first withdrawal.

## Not known yet

- Whether a session can hold this. A step has about 0.4 MB of state for 16,500 patterns and 0.8 MB for 33,000, and there are tens of thousands of steps. Holding all of them would take about 10 GB or more. *Estimated.* If it does not fit, A keeps fewer results and has to compute some again, and that is counted.
- What the identity of each result costs at these sizes. Work on Knotrail's #164 may lower it. The test does not wait for that.

## Approved on 2 January 2027

1. A withdrawn lesson leaves an empty place, the same one in A and in B.
2. One position, or one pair of practice games, is the unit.
3. Practice games are always played again.
4. The small course only.
