# Knotrail Zero

Can the learning loop of AlphaGo Zero be built without a neural network?

A research project of 27 December 2026. It plays games against itself, searches with Monte Carlo tree search, and learns an evaluation that is a small graph of generic operations. No neural network, no human games, and no tactic written by hand. The learned evaluation is stored in [Knotrail](https://github.com/chrishayuk/knotrail) v0.8.0 as published revisions, and Knotrail can run it.

**This is an experiment, not a library.** Results, failures and limits are in [REPORT.md](REPORT.md). In short: on tic-tac-toe and Connect Four the loop works and the learned graph makes search need far fewer simulations, but it does not yet make search an order of magnitude cheaper in processor time.

## What is in it

| File | What it does | Knows a game? |
|---|---|---|
| `src/game.rs` | Rules of "k in a row": tic-tac-toe and Connect Four | Yes, this is all of it |
| `src/mcts.rs` | Monte Carlo tree search, positions shared or not, stop and resume | No |
| `src/model.rs` | The learned evaluation: weighted counts of small cell templates | No |
| `src/learn.rs` | Fits weights, grows templates by beam search, keeps what held-out games confirm | No |
| `src/selfplay.rs` | Self-play, the only source of experience | No |
| `src/arena.rs` | Matches with processor time per move | No |
| `src/solve.rs` | Ground truth: full solution of tic-tac-toe, late Connect Four positions | A measuring instrument, never shown to the learner |
| `src/knot.rs` | The evaluation and a search as Knotrail graphs | No |
| `src/bin/zero.rs` | The experiments | |

## Run it

```sh
scripts/check.sh                                  # build and all tests
cargo run --release --bin zero -- truth           # ZERO-001, tic-tac-toe against its solution
cargo run --release --bin zero -- learn --game tic-tac-toe --seed 1
cargo run --release --bin zero -- learn --game connect-four --seed 1 --generations 10 --games 2000 --sims 300 --out work/c4-1
scripts/evaluate.sh work/c4-1 c4-seed-1           # arena, solved positions, ladder, ablation, Knotrail
scripts/perf.sh NAME [KNOTRAIL_CHECKOUT]          # ZERO-PERF, three benchmarks of the engine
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
