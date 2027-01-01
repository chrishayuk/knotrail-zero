# Knotrail Zero

**Nobody told this learner that four in a row wins.** It saw only unfinished games of Connect Four. Out of 1,296,603 possible patterns, it kept three.

```text
                 o        o . . .
                 o        . o . .
                 o        . . o .
  o o o o        o        . . . o

 Horizontal   Vertical    Diagonal, and its mirror image
```

Those are all the ways to win. Run it yourself:

```sh
python3 scripts/reproduce.py discovery
```

Random games in, three shapes out, on seven different games. You need Rust and Python, and about two minutes. Or run it [in your browser](https://knotrail.org/zero/discovery).

**How it can know.** When somebody wins, the game stops. So a board from an unfinished game never contains a win. Most patterns are missing from such boards because they are rare. These three should have turned up, because all their parts are common, and they never did.

**What it did next.** It combined those patterns into a new tactic: prefer a move that leaves two different places to win. In 61 positions where the earlier player lost or drew, the new one wins against every defence. `python3 scripts/reproduce.py guarantees` checks that.

**What it was given.** The kind of pattern to look for, two to six cells, the same wherever it is shifted or mirrored. A rule for how much evidence is enough. General ways to count. Ask it for seven in a row, which it cannot describe, and it finds nothing: `python3 scripts/reproduce.py failure`.

## The player

Zero also learns to play, by playing against itself. It has no neural network, no human games and no tactics written by hand. This player was given the rules, including what counts as a win. The learner above was not.

Against [ARENA Education's network](https://huggingface.co/arena-education/2.5-alphazero-connect4-weights), trained by somebody else in the style of AlphaZero:

Championship II, where the network ran in our Python search:

| Time for each move | Zero III's share of the points |
|---|---:|
| No search | 35.55% |
| 100 ms | 50.05% |
| 1 second | 58.45% |

It is not DeepMind's AlphaZero. **A faster opponent made it closer.** We then ran the same network in faster native code. At one second Zero III scored 53.91% and ordinary search with nothing learned 44.68%, over 1,024 games each on the same openings. At 100 ms Zero III scored 47.07%, and lost. So at one second what Zero learned is worth about nine points against this opponent, on this machine. [The rematch](foundation/native-clock/RESULTS.md). [An earlier, smaller test](search-study/iii/controls.md) could not separate the two. More objections, and what we can answer: [Why you might not be impressed](https://knotrail.org/zero/doubts).

## One learner, two games

The newer learner in `src/general/` learned Connect Four and Othello with the same code, from the rules and its own games. In Connect Four, after four generations from nothing, it scored 41.65% against the same network with no search on either side. Zero III scored 39.31% on those openings. Those were development games.

It then practised against itself without search, and two such players were joined into one. In a match whose rules and openings were fixed beforehand, that player **beat the network with no search on either side: 53.98% [52.87, 55.09] over 4,096 games**. It has 27,430 patterns that can be read, no neural network, and no supplied check for a win or a block. It then [won a championship without search](results/general/field/README.md) against the network and two earlier Zeros. One command then [repeated the whole training from a new seed](results/general/again/README.md): that player scored 53.93% [52.79, 55.07] on other openings. [The match, and how it learned](results/general/official/README.md). [The learner, and what did not help](results/general/README.md).

**Research in progress: a perfect player.** Connect Four is solved, so a player could be taught until it wins against every defence. [Where that stands](results/perfect/README.md): a solver-taught player that holds the win against random defence, and what stalled after that.

## Read on

- [REPRODUCE.md](REPRODUCE.md): one command for each claim, what reproduces exactly, what failed, and the earlier work this stands on
- [STUDIES.md](STUDIES.md): the experiments up to Championship II
- [REPORT.md](REPORT.md): the full report
- [foundation](foundation/README.md): the later work. What was tried to make the players better, what helped and what did not
- [othello-web](othello-web/README.md): the same ideas on Othello, in your browser. Open `othello-web/standalone.html`
- [RESEARCH.md](RESEARCH.md): the later studies, and how to reproduce them
- [knotrail.org/zero](https://knotrail.org/zero): play against it, and look inside

This is an experiment, not a library. It is built on [Knotrail](https://github.com/chrishayuk/knotrail), an engine for versioned computation, and uses only its public interface. The source uses Knotrail 0.10.2. The championships were played on 0.8.0. The learning loop of the original player keeps its state there. The three patterns and the tactic are a graph in [tactic](tactic/src/lib.rs), where you can take out a pattern and see the tactic fall. The search that found them, and the fast player, are ordinary Rust.

## What is in it

| File | What it does | Knows a game? |
|---|---|---|
| `src/game.rs` | Rules of "k in a row": tic-tac-toe and Connect Four | Yes, this is all of it |
| `src/mcts.rs` | Monte Carlo tree search, positions shared or not, stop and resume | No |
| `src/model.rs` | The learned evaluation: weighted counts of small cell templates | No |
| `src/learn.rs` | Fits weights, grows templates by beam search, keeps what held-out games confirm | No |
| `src/policy.rs` | The learned move policy: which moves deserve a look | No |
| `src/teach.rs` | Teaches the policy from the searches of self-play | No |
| `src/teach/compose.rs` | Learns how a pattern at one legal move changes the score of another | No |
| `src/cycle.rs` | The learning loop, step by step. Its state is a Knotrail repository, and a stopped loop goes on | No |
| `src/setup.rs` | Everything that decides how a loop goes, the version of its rules, and how both are stored | No |
| `src/gate.rs` | Whether a candidate replaces the holder: a fixed match, or games until the answer is clear | No |
| `src/mind.rs` | What a player has learned, evaluation and policy together | No |
| `src/selfplay.rs` | Self-play, the only source of experience | No |
| `src/starts.rs` | Starting positions drawn from random play, earlier players and their disagreements | No |
| `src/arena.rs` | Matches with processor time per move | No |
| `src/solve.rs` | Ground truth: full solution of tic-tac-toe, late Connect Four positions | A measuring instrument, never shown to the learner |
| `src/exam.rs` | Solved late positions as a test without an opponent | A measuring instrument, never shown to the learner |
| `src/tactics.rs` | A ladder of tactics, from the win at once to the win forced to the end | A measuring instrument, never shown to the learner |
| `src/plan.rs` | A prepared plan: the Knotrail graph read once, then run fast | No |
| `src/knot/` | The evaluation and a search as Knotrail graphs. `names.rs` holds every label and number of the format | No |
| `src/bin/zero/` | The experiments, one file each | |
| `src/bin/perf/` | ZERO-PERF, the benchmarks of the engine | |
| `src/general/` | The newer learner: discovery, self-play, patterns that grow from patterns, all kept in Knotrail. [What it has reached](results/general/README.md) | Only `games.rs`, the rules of Connect Four and Othello |
| `src/foundation.rs` | The acquisition path that both games share, on Knotrail Learn | The sizes of Connect Four and Othello |
| `championship2/`, `tactic/` | Zero III as it played, and its tactic as a Knotrail graph | Connect Four |
| `neural/` | The neural opponents, and the programs that play them | Connect Four |
| `web/`, `othello-web/` | The engines in the browser | One each |
| `search-study/`, `foundation/` | The later studies, each with its own programs | Connect Four and Othello |
| `arena/` | [Zero Arena](arena/README.md), a macOS app to watch, play and look inside | |

## Run it

```sh
scripts/check.sh                                  # build, all tests, file sizes; --arena adds the app
cargo run --release --bin zero -- truth           # ZERO-001, tic-tac-toe against its solution
cargo run --release --bin zero -- learn --game tic-tac-toe --seed 1
cargo run --release --bin zero -- learn --game connect-four --seed 1 --generations 10 --games 2000 --sims 300 --out work/c4-1
cargo run --release --bin zero -- learn --policy --game connect-four --seed 1 --generations 10 --games 2000 --sims 300 --out work/closed-1  # ZERO-014
cargo run --release --bin zero -- learn --policy --adaptive --game connect-four --seed 1 --out work/adaptive-1  # the adaptive gate; also --window and --past
cargo run --release --bin zero -- rejudge --file work/closed-1/learning.knotrail --pairs 2000  # ZERO-014, every candidate again; also exam, against-fixed, round-robin, experience
scripts/diagnose.sh 1 work/c4-stored-1/learning.knotrail  # ZERO-014, everything about where a loop stopped getting better
scripts/experiment.sh --train-only baseline 1 15 600
scripts/experiment.sh --train-only starts 1 15 600
target/release/zero compare --files work/experiments/baseline-1-15-600/learning.knotrail,work/experiments/starts-1-15-600/learning.knotrail --reference 10 --generation 15
target/release/zero direct --files work/experiments/starts-1-15-600/learning.knotrail  # every generation without search
target/release/zero direct --files results/depth/seed-1-gen-15.composition  # saved policy with and without its links
scripts/depth.sh  # after training both pilots for seeds 1, 2 and 3
scripts/composition.sh all 8  # after the three mixed-start pilots
scripts/composition.sh withdraw 8  # just the saved students, 100 down to zero simulations
target/release/zero direct-ladder --files results/retention/models/3-confirmed.policy --budgets 100 --match-pairs 2401 --match-seed 82001
python3 scripts/retention-audit.py  # cross-check the saved evidence
scripts/retention.sh all 8  # regenerate after the three mixed-start pilots
scripts/counterfactual.sh 1 COPY_OF_A_REPOSITORY 2 1  # ZERO-014, the loop goes on as if one verdict had been the other
scripts/full-loop.sh work/full-loop                   # the loop at full size against bench/full-loop, half an hour
scripts/baseline.sh > results/perf-baseline.txt      # ZERO-PERF-006, our evaluator on recorded positions
scripts/evaluate.sh work/c4-1 c4-seed-1 6 --seed 1 --games 2000 --sims 300  # arena, solved positions, ladder, ablation, Knotrail
cargo run --release --bin zero -- learn-policy --game connect-four --model bench/c4-seed-1.model --games 4000 --out work/policy.txt
cargo run --release --bin zero -- every-exploration --game connect-four --model bench/c4-seed-1.model --policy bench/c4-seed-1.policy  # equal processor time
scripts/perf.sh NAME [KNOTRAIL_CHECKOUT]          # ZERO-PERF, benchmarks of the engine
```

Every run is deterministic for a seed, whatever the number of threads. Processor times are not.

`zero compare` reads completed Connect Four generations. It tests the players on the same solved positions and open tactics, then repeats those tests with the learned policy switched off. The match scores use the full player against conventional search with ten times the simulations. Omit `--train-only` from `scripts/experiment.sh` for the full tactics and learning curves of a single run.

## Reading a template

A template is a few cells with the contents each accepts. It is tried at every place on the board, and the evaluation counts where it fits. In the pictures, rows are separated by `/`, top row first:

| Letter | Accepts | Letter | Accepts |
|---|---|---|---|
| `m` | mine (the player to move) | `M` | mine or empty |
| `t` | theirs | `T` | theirs or empty |
| `e` | empty | `s` | mine or theirs |
| `#` | off the board | `f` | mine, theirs or off the board |

Any other character is a hex digit for another set: 1 empty, 2 mine, 4 theirs, 8 off the board, added up. So `a` is mine or off the board.

## Licence

[Apache License 2.0](LICENSE). ARENA Education's network is not included and has its own terms.