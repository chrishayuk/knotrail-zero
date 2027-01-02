# Check it yourself

You need Rust 1.98 or later, Python 3.12 and Git. The first build fetches [Knotrail](https://github.com/chrishayuk/knotrail) at the versions fixed in each `Cargo.lock`. The commands below need no other download, no network weights and no solver.

| Claim | Command | Time on an Apple M3 Max |
|---|---|---|
| A learner that sees only unfinished games finds the winning lines of seven games | `python3 scripts/reproduce.py discovery` | 2 minutes |
| It fails at Connect Seven | `python3 scripts/reproduce.py failure` | seconds |
| In 61 positions where the earlier player lost or drew, the new one wins against every defence | `python3 scripts/reproduce.py guarantees` | 2 minutes, mostly the build |
| The tactic, stored as a Knotrail graph, gives the scores of Zero III bit for bit in 99,248 positions, and falls when a pattern that it needs is taken out | `python3 scripts/reproduce.py tactic` | 3 minutes |
| Both championships add up, game by game | `python3 scripts/reproduce.py records` | seconds |
| Zero beat the network without search: all 12,288 games add up, and the stored player makes the same 117,889 moves | `cargo build --release --example zero`, then `python3 results/general/official/check.py target/release/examples/zero` | a minute, mostly the build |
| The training repeats: a second player, made from a new seed with one command, also beat the network without search. 12,288 games add up, and both Zeros make the same 161,674 moves | `cargo build --release --example zero`, then `python3 results/general/again/check.py target/release/examples/zero` | a minute, mostly the build |
| The championship without search: 12,288 games add up, and the new Zero makes the same moves | `cargo build --release --example zero`, then `python3 results/general/field/check.py target/release/examples/zero` | a minute, mostly the build |
| The newer learner's 1,024 games against the network add up, and its stored player makes the same 9,821 moves | `cargo build --release --example zero`, then `python3 results/general/check.py target/release/examples/zero` | a minute, mostly the build |

Each command stops with an error if a result differs from the record.

The matches were played on Knotrail v0.8.0. The source has since moved to 0.11.0, so `records` takes the published revision out of Git and runs the audits there, on the records as they are now. It needs a full clone.

## What comes out the same, and what does not

**The same everywhere:** the discovery, the failure, the guarantees and the recounts. The seeds are fixed. For the standard 7 × 6 game the original study also left out some openings that were kept for later tests. The three shapes come out the same without that step. The count of patterns never seen can differ slightly, and the command says so in its source.

**Different on every machine:** matches with a clock. A faster processor gives both players more simulations, and not in the same proportion. Expect the scores to move.

**Not rebuilt by these commands:** the training of the Zero III player. Its study is in [results/represent2](results/represent2/README.md) and its [reproduction notes](results/represent2/reproduce.md) list the local files that it needs. Some are not in this repository.

## The commit behind each number

| Number | Record | Commit |
|---|---|---|
| 3 of 1,296,603 patterns, 7 of 8 games, 522,351 placements | [results/discover](results/discover/README.md) | programs frozen at `39eaf51`, reported at `12f3da7` |
| 61 positions | [results/discover](results/discover/README.md) | `12f3da7` |
| Championship I, 57.91% at one second | [results/clock-cup](results/clock-cup/README.md) | frozen at `557064c`, reported at `c7f5edf` |
| Championship II, 58.45% at one second | [results/championship2](results/championship2/README.md) | frozen at `5df09ae`, reported at `b8afdaa` |

The reports name older identifiers for the same commits. [COMMITS.md](COMMITS.md) leads from one to the other.

## The solver and the learner

A solver is used in this repository, and it matters where. **It never took part in training, choosing or playing for a published Zero player.** It is used to examine players afterwards, and to train the diagnostic students of [results/privileged](results/privileged/README.md) and part of [results/represent2](results/represent2/README.md). Those students are not published as players. The autonomous student is described in [renewal.md](results/represent2/renewal.md).

## What did not work

- **Connect Seven.** Its winning line is wider than the two to six cells that the learner can describe.
- **Training for longer.** Every schedule that was extended to 500 steps lost guarantees that the player had at the start: [results/consolidate](results/consolidate/README.md).
- **A deeper, layered design.** The recursive player scored 11.13% against ARENA without search, and a plainer control 18.60%: [results/represent](results/represent/README.md).
- **Better lessons for the old player.** Perfect instruction did not close the gap: [results/privileged](results/privileged/README.md).
- **The newest computation in whole games.** 38.18% became 38.77%, which could be chance: [results/discover](results/discover/README.md).

## What is not ours

ARENA Education's network and its solved positions are not in this repository. [scripts/fetch-arena.sh](scripts/fetch-arena.sh) downloads both from their publisher and checks them. They have their own terms.

## Earlier work

- James D. Allen and Victor Allis solved Connect Four independently in October 1988. That is why a guarantee can be checked here at all.
- Michael Buro built evaluations from learned conjunctions of simple features for Othello: [From Simple Features to Sophisticated Evaluation Functions](https://doi.org/10.1007/3-540-48957-6_8), 1998.
- Simon Lucas trained n-tuple systems for Othello by self-play: [Learning to Play Othello with N-Tuple Systems](https://repository.essex.ac.uk/3820/), 2008.
- Markus Thill, Patrick Koch and Wolfgang Konen did so for this very game: [Reinforcement Learning with N-tuples on the Game Connect-4](https://doi.org/10.1007/978-3-642-32937-1_19), 2012.
- Yngvi Björnsson learned the rules of board games from watching play: [Learning Rules of Simplified Boardgames by Observing](https://ebooks.iospress.nl/publication/6968), 2012.
- Andrew Cropper, Richard Evans and Mark Law set out the general problem of learning a game's rules from its traces: [Inductive General Game Playing](https://doi.org/10.1007/s10994-019-05843-w), 2020.