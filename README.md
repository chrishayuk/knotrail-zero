# Knotrail Zero

Can the learning loop of AlphaGo Zero be built without a neural network?

It has two aims:

- **Make strong players that learn as AlphaZero does, without a neural network.** Self-play, search and learned judgement, with everything that was learned open to inspection.
- **Prove the Knotrail engine.** Zero is a consumer of [Knotrail](https://github.com/chrishayuk/knotrail) with a workload unlike any other: it uses only the public interface, checks every result bit for bit, and measures where the engine should improve.

A research project begun on 27 December 2026. It plays games against itself, searches with Monte Carlo tree search, and learns an evaluation that is a small graph of generic operations. No neural network, no human games, and no tactic written by hand. The learning loop keeps its state in Knotrail v0.8.0, one published commit for each step, and Knotrail can run what was learned.

**This is an experiment, not a library.** Results, failures and limits are in [REPORT.md](REPORT.md). In short: on tic-tac-toe and Connect Four the loop works, and on Connect Four the learned player is slightly ahead of conventional search at equal processor time (0.53 to 0.59 of the points, by training run). Training three times as long lost that lead. An order of magnitude less search for the same strength has not been reached.

## What is in it

| File | What it does | Knows a game? |
|---|---|---|
| `src/game.rs` | Rules of "k in a row": tic-tac-toe and Connect Four | Yes, this is all of it |
| `src/mcts.rs` | Monte Carlo tree search, positions shared or not, stop and resume | No |
| `src/model.rs` | The learned evaluation: weighted counts of small cell templates | No |
| `src/learn.rs` | Fits weights, grows templates by beam search, keeps what held-out games confirm | No |
| `src/policy.rs` | The learned move policy: which moves deserve a look | No |
| `src/teach.rs` | Teaches the policy from the searches of self-play | No |
| `src/cycle.rs` | The learning loop, step by step. Its state is a Knotrail repository, and a stopped loop goes on | No |
| `src/setup.rs` | Everything that decides how a loop goes, the version of its rules, and how both are stored | No |
| `src/gate.rs` | Whether a candidate replaces the holder: a fixed match, or games until the answer is clear | No |
| `src/mind.rs` | What a player has learned, evaluation and policy together | No |
| `src/selfplay.rs` | Self-play, the only source of experience | No |
| `src/arena.rs` | Matches with processor time per move | No |
| `src/solve.rs` | Ground truth: full solution of tic-tac-toe, late Connect Four positions | A measuring instrument, never shown to the learner |
| `src/exam.rs` | Solved late positions as a test without an opponent | A measuring instrument, never shown to the learner |
| `src/tactics.rs` | A ladder of tactics, from the win at once to the win forced to the end | A measuring instrument, never shown to the learner |
| `src/plan.rs` | A prepared plan: the Knotrail graph read once, then run fast | No |
| `src/knot/` | The evaluation and a search as Knotrail graphs. `names.rs` holds every label and number of the format | No |
| `src/bin/zero/` | The experiments, one file each | |
| `src/bin/perf/` | ZERO-PERF, the benchmarks of the engine | |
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
scripts/counterfactual.sh 1 COPY_OF_A_REPOSITORY 2 1  # ZERO-014, the loop goes on as if one verdict had been the other
scripts/full-loop.sh work/full-loop                   # the loop at full size against bench/full-loop, half an hour
scripts/baseline.sh > results/perf-baseline.txt      # ZERO-PERF-006, our evaluator on recorded positions
scripts/evaluate.sh work/c4-1 c4-seed-1 6 --seed 1 --games 2000 --sims 300  # arena, solved positions, ladder, ablation, Knotrail
cargo run --release --bin zero -- learn-policy --game connect-four --model bench/c4-seed-1.model --games 4000 --out work/policy.txt
cargo run --release --bin zero -- every-exploration --game connect-four --model bench/c4-seed-1.model --policy bench/c4-seed-1.policy  # equal processor time
scripts/perf.sh NAME [KNOTRAIL_CHECKOUT]          # ZERO-PERF, benchmarks of the engine
```

Every run is deterministic for a seed, whatever the number of threads. Processor times are not.

## Reading a template

A template is a few cells with the contents each accepts. It is tried at every place on the board, and the evaluation counts where it fits. In the pictures, rows are separated by `/`, top row first:

| Letter | Accepts | Letter | Accepts |
|---|---|---|---|
| `m` | mine (the player to move) | `M` | mine or empty |
| `t` | theirs | `T` | theirs or empty |
| `e` | empty | `s` | mine or theirs |
| `#` | off the board | `f` | mine, theirs or off the board |

Any other character is a hex digit for another set: 1 empty, 2 mine, 4 theirs, 8 off the board, added up. So `a` is mine or off the board.
