# Can Zero use its own telemetry to choose what to learn next?

Written on 1 January 2027, before any of these lessons or players existed.

**The player.** 800 trees taught with 320,297 boards from the self-play of Zero Guided ([learned.rs](../../examples/learned.rs)). It is given the rules, what stands on each square, and the three winning lines that Zero discovered. No check for a win or a block, and no supplied measurements. Telemetry compared it with its own teacher's search on 40,000 other boards: 68.6% of what it lost was in quiet boards, with no win and no block to play, at 12 to 29 stones.

**Three students.** Each gets the same first lessons and 100,000 more, from games of the player against itself. Every added lesson is a search of 3,000 simulations by Zero Guided.

| Student | The added boards |
|---|---|
| any | one in four of all boards |
| stage | one in four of the quiet boards at 12 to 29 stones |
| targeted | quiet boards at 12 to 29 stones where the player and a search of 200 simulations choose differently |

Number of trees, depth, rate, share and seed are the same. The quick searches are an extra cost of "targeted", and are reported.

**What counts.** The search effort lost per board, on two sets that taught nobody: 40,000 boards from Zero Guided's games, and 30,000 from the player's own games with another seed. Targeting works if "targeted" loses less than "any" on both, with intervals of 95% that do not overlap. "stage" shows whether knowing the stage would have been enough. Then 1,024 games each against ARENA without search, from development openings, as a second measure.

One training seed for each student, so a small difference is not evidence.
