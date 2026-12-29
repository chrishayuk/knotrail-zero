# Zero III · Acquired Intelligence

Can a direct policy learn to make decisions that previously required search? In this first experiment, the original 480 terms could select **every one of the 1,423 moves** where ARENA alone was optimal if weights were allowed to change for each board. A single set of weights could not satisfy all the demands together. Even after removing obvious pairs of conflicting decisions, **none of six 1,024-position tests** allowed exact imitation of the search teacher.

The new players made small gains. **ARENA Direct still won all three matches.** The championship references remain unchanged.

[Predeclared design](protocol.md) · [Match scores](scores.csv) · [Full assessment](panels.csv) · [Reproduction](methods.md)

## DIRECT-001 · Where Zero loses

We asked both frozen direct players to choose on the same 19,275 distinct move prefixes from the previous 1,024 search-free games. Different prefixes may reach the same board. The [independent referee](referee.txt) found 9,111 consequential decisions with at least two possible game outcomes. A correct move preserves the best achievable win, draw or loss under perfect continuation.

| Stones already played | Consequential decisions | Zero optimal | ARENA optimal | Zero alone right | ARENA alone right | Net points conceded by Zero in play |
|---|---:|---:|---:|---:|---:|---:|
| 6–13 | 3,441 | 70.44% | 80.82% | 257 | 614 | 146 |
| 14–27 | 4,323 | 72.94% | 85.15% | 182 | 710 | 107.5 |
| 28–41 | 1,347 | 91.46% | 96.81% | 27 | 99 | 14.5 |
| All | 9,111 | 74.73% | 85.24% | 466 | 1,423 | 268 |

The last column follows every actual turn, including repeated prefixes and recoveries. A drop from win to draw or draw to loss costs half a point. A drop from win to loss costs a full point. Subtracting the opponent's corresponding losses accounts for the entire shortfall from parity. On common consequential positions, Zero made 1,129 win-to-loss choices versus 560 for ARENA. These comparisons count decisions on shared positions. Several come from the same game.

## DIRECT-002 · A concrete representational limit

![Two moves in the far column reverse which move is required](conflict.svg)

These are two recorded positions with Yellow to move. Column 5 is the only winning move on the left. On the right, only column 3 avoids defeat. The legal moves change, but the ordered list of terms for column 3 is identical on the two boards. The same holds separately for column 5. Every fixed reweighting gives the same relative ranking in both situations. The tie rule always favours column 3. The parent actually chose column 2 on both, and the two decisions could not both be corrected through weights alone.

For an isolated board there is an exact test. Give each term that fires on the desired move weight +1 and every other term −1. Every different activation vector scores strictly less. Only an earlier legal move with identical activations can prevent selection. We checked the signatures without fitting or deploying any weights from the external assessments. All 1,423 ARENA-only choices pass. We found two disjoint [conflicting pairs](conflicts.txt) among 3,847 distinct match boards with a unique optimal move. These examples establish the mechanism. They cannot explain most of the competitive deficit on their own.

### Can a single policy reproduce the 512-simulation teacher?

On self-play only, we asked whether any real-valued weights on the fixed terms can rank the teacher choice first under the actual tie rule. This ignores fitting cost and generalisation. Each cell counts blocks for which every choice can be reproduced. Only self-play enters the linear programs.

| Decisions in a block | Feasible blocks / 24 |
|---|---:|
| 64 | 24 |
| 128 | 24 |
| 256 | 24 |
| 512 | 22 |
| 1,024 | 0 |

These are numerical feasibility tests. Different block sizes reuse positions. A failed block could miss just one decision. This does not bound optimal playing strength or rule out a 90% solver score. The teacher can choose among several equally good moves.

We also found 107, 99 and 103 disjoint contradictions in the three training histories by comparing exact activation lists. For each history every fixed reweighting must miss at least that many teacher choices. These are lower bounds. The broader templates broke 104 of the 309 original conflicts at the signature level, versus 14 for local growth. Neither variant separated the two demonstrated match pairs. Separating signatures only creates an opportunity to learn the right ranking.

### Follow-up with obvious conflicts removed

We screened held-out teacher decisions for directly opposing score differences and impossible ties before testing six blocks per size. The added terms were already frozen. Each column has its own hypothetical unrestricted weights for each block.

| Decisions | Original 480 | +96 local | +96 wider |
|---|---:|---:|---:|
| 512 | 6/6 | 6/6 | 6/6 |
| 768 | 0/6 | 4/6 | 2/6 |
| 1,024 | 0/6 | 0/6 | 0/6 |

This is evidence of joint constraints beyond the simplest pair conflicts. Additional breadth separated more known pairs but gave no consistent advantage in joint feasibility. [First test](capacity.txt) · [History 1](transfer-301001.txt) · [History 2](transfer-301002.txt) · [History 3](transfer-301003.txt)

## DIRECT-003–006 · Learning from search

The frozen Guided teacher generated 3,456 self-play games in three streams. We recorded 82,999 decisions, including internal assessment games. Alternatives came from Zero's own search. No external moves, solver labels, tactical categories or neural predictions entered training.

The table shows mean optimal counts across three histories. Each full update has a second variant halfway back toward the parent in weight space. The parent scored **4,924/6,705** on the public test and **6,809/9,111** on earlier match positions.

| Target or expansion | Public, full update | Public, half update | Match positions, half update |
|---|---:|---:|---:|
| 100 visits | 4,971.0 | 4,976.3 | 6,845.0 |
| 512 visits | 4,975.7 | 4,984.7 | 6,855.3 |
| 512 visits plus realised outcome | 4,977.0 | 4,990.0 | 6,854.3 |
| Shuffled future value difference | 4,967.0 | 4,983.7 | 6,858.3 |
| Linked four-ply alternatives | 4,979.3 | 4,987.0 | 6,856.3 |
| Linked plus 96 local terms | 4,994.0 | 4,996.0 | 6,854.7 |
| Linked plus 96 wider terms | 4,994.0 | 4,996.3 | 6,855.0 |

The linked and shuffled variants reverse order between the two assessments after blending. The wider and local variants were almost level. We tested multi-turn credit in the training target. We have not demonstrated a reusable multi-turn program or a reliable benefit from those links. All 42 revisions deploy as additive policies with no search.

## DIRECT-007 · Retention and generalisation

Each stream selected its student by agreement with search on held-out self-play. All selected half updates. On the 6,705-position assessment, the primary student gained 181 optimal decisions and lost 120. Excluding public boards that matched a training root or logged continuation, including mirrors, still gave 4,893/6,569 versus the parent's 4,837.

We separately tested every legal defence on 3,122 distinct late positions drawn from the old Direct matches. These have at least 20 stones, a theoretical win and no immediate winning move. This retrospective diagnostic excludes transpositions and mirrored duplicates. Every proof finished.

| Player | Original guarantees retained | Lost | Acquired relative to parent | Total |
|---|---:|---:|---:|---:|
| Parent | 1,556 | 0 | 0 | 1,556 |
| Primary · wider | 1,475 | 81 | 103 | 1,578 |
| Replication 2 · short | 1,516 | 40 | 86 | 1,602 |
| Replication 3 · short | 1,505 | 51 | 99 | 1,604 |

All three gained more than they lost. None preserved all prior strategies. Acquisitions are relative to the parent only, with no claim of novelty across the entire historical inventory. [Per-position guarantees and counterexamples](guarantees.txt)

## DIRECT-008 · Independent search-free championship

We froze selection before scoring any students externally. All four players faced ARENA Direct on the same 512 new six-ply starts with both colours. The original 23.83% came from different openings. Compare each student with the 21.83% parent control here.

| Zero player | Public accuracy | W/D/L vs ARENA | Score | Change vs parent, paired 95% interval in points |
|---|---:|---:|---:|---:|
| [Parent](match-direct.txt) | 73.44% | 188/71/765 | 21.83% | — |
| [Primary](match-wide-half-301001.txt) | 74.35% | 208/69/747 | 23.68% | +1.86 [−0.12, +3.84] |
| [Replication 2](match-short-half-301002.txt) | 73.87% | 210/67/747 | 23.78% | +1.95 [+0.27, +3.63] |
| [Replication 3](match-short-half-301003.txt) | 74.50% | 199/69/756 | 22.80% | +0.98 [−0.72, +2.68] |

The primary comparison against 50% failed. Its score interval is 21.44–25.93%. The three students share a pretrained parent and evaluation population. Replication 2's positive change is a secondary result. Neither competitive target was reached. The 256 separate confirmation openings remain reserved.

**Next question.** How many consequential mistakes are unavoidable when one shared set of weights must realise a set of acceptable moves per board? Measure that cost on autonomous continuations before spending more compute on exact imitation.
