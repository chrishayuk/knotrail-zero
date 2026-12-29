# Zero Arena

A native macOS app to watch Knotrail Zero play Connect Four, play against it, and look inside it. Everything runs on this Mac. Rust runs the local players and validates the board. Optional neural opponents run in a separate local Python process.

```sh
arena/build.sh                          # tests, then target/Zero Arena.app
open "target/Zero Arena.app"
```

It needs macOS 14, Rust and Xcode 15 or later.

## Pages

| Page | What it is for |
|---|---|
| **Match** | Choose human, historical, championship, neural or conventional players. The search tree, the visits and the expected moves are shown while a player thinks. The strip below goes back to any move, and play can go on from there |
| **Evolution** | The position of the match in front of all ten generations of a training run, and how strong each generation is (`Players/strength.txt`, measured by `zero ladder`) |
| **Laboratory** | One position, two futures: the player with everything it learned, and the same player without the terms you switch off |
| **Retention** | 1,091 solved positions against every player of a run of 30 generations: right from the start, learned, lost again, never right. A row opens as a board with the move that each player chose |
| **Tournament** | [Frozen benchmark](../results/tournament/README.md) with 66 qualifiers, 15 finalists, a round robin and opponent ladders for Direct and Guided |

Open **Tournament** with ⌘5. Choose an event, filter by track and select a player to see its match record, processor time, score interval and endgame accuracy. The round robin always counts all 14 opponents. The filter changes which players appear. For the largest comparison choose **All sequences • MCTS 100**. The table uses archived results in `Players/tournament.json`. Select any of the three frozen reference rows and click **Play against** to start a game as first player.

**Match → Player** includes [Zero Direct, Guided and Champion](../results/championship/README.md) alongside the historical generations. Direct displays the move distribution without any search or predicted win percentage. The two guided references default to 100 simulations. **Neural opponents** includes **ARENA AlphaZero** from ARENA Education, which defaults to the direct policy, and XS, S and M with 16 simulations by default. All four support direct play and search. To include the frozen external checkpoint on a fresh checkout, run `scripts/fetch-arena.sh` before building. The app checks the local weight file at load time and never downloads a model during play. See [Python setup and external opponent protocol](../neural/README.md). Run `ZERO_TEST_NEURAL=1 arena/build.sh` to exercise all four neural players after fetching the checkpoint.

What is drawn is the search that chooses the move, not an illustration of it. A test compares its choice with the player that was measured in the [report](../REPORT.md).

## Moments

The Laboratory begins with positions where one learned term decides: with it the player keeps a won or drawn position, without it the player gives that away. The exact solver judges both moves; no player may see it. `zero moments` finds them, and each happens with 100, 200, 500 and 1,000 simulations.

**They are chosen examples,** and they are for the player without the move policy. Over all positions looked at, taking out one term gives the value away only slightly more often than it saves it. The numbers are in the report. A moment shows that a term causes a choice, not that every term is good.

## Keys

| Key | Action |
|---|---|
| Space | Play or pause |
| Return | One move |
| ← → | One move back or forward |
| ⌘← ⌘→ | Start or end of the match |
| ⌘I | Inspect this position in the Laboratory |
| ⌘T, ⇧⌘P | Laboratory: let both think, play both on |
| ⌘R, ⇧⌘R | Laboratory: rewind both, restore all terms |
| ⇧⌘F | Recording layout: only the match |
| ⌘1 to ⌘5 | Pages |
| ⌘N ⌘O ⌘S | New, open, save match |

A saved match (`.zeromatch`, JSON) holds the players, the seed, the moves and every thought, so it is shown again without computing. Its moves are checked against the rules when it is opened.

## Parts

| Folder | Contents |
|---|---|
| `bridge/` | Rust static library with a C interface that answers in JSON |
| `Interop/` | The C header |
| `ZeroArena/Engine/` | Swift side of that interface, the players, every number that is a choice (`Tuning.swift`) |
| `ZeroArena/Match/` | State of a match, a recording and the Laboratory |
| `ZeroArena/Views/` | Drawing. `Theme.swift` holds every colour |
| `Players/` | Ten generations of three training runs, each run with its move policy, the moments, and the answers of three longer runs (`exam-seed-N.txt`, written by `zero exam --answers`) |

`ZeroArena --snapshots FOLDER` writes a picture of every page without opening a window, to check the layout.

## Not there yet

Export to video, live tournaments and other games.

## Championship II review

Use the Standings edition picker to switch between the archived tournament and
the new 18-player field. Choose an ARENA event to see both Direct and the five
CPU clocks. Choose Against Championship I for head-to-head matches between
corresponding editions on the same openings. Scores include half points for
draws. The solver row counts optimal outcome classes on 6,705 decisions.

The player menu includes Zero III Direct, Guided and Champion. These use the
embedded autonomous DISCOVER scorer. The two search players use a fixed number
of simulations per move in the app. Their display shows root visits and the
selected column. A move can have the most visits and still be excluded by the
learned filter. Clock results are archived measurements. Selecting a match in
the leaderboard does not set a CPU deadline for interactive play.
