# Zero Guided wins the one-second comparison

Zero Guided scored **57.91%** against the frozen [ARENA Education Connect Four network](https://huggingface.co/arena-education/2.5-alphazero-connect4-weights) with each player allowed one process CPU second per move. On 512 fresh six-move openings played in both colours, Zero won 549 games, drew 88 and lost 387. Its paired 95% interval was **55.73–60.09%**. The earlier 32-game pilot scored 57.81%. No pilot games entered this result.

[Protocol committed before play](protocol.md) · [Every opening pair](paired.csv) · [Clock measurements](timing.csv) · [Terminal replays](replay/README.md)

![Direct and timed scores with paired 95% intervals](ladder.svg)

## Two different competitive outcomes

| Match | Games | Zero W/D/L | Zero score | Paired 95% interval | CPU ms per turn, Zero / ARENA |
|---|---:|---:|---:|---:|---:|
| [Direct](games-direct.txt) | 1,024 | 213 / 62 / 749 | 23.83% | 21.62–26.04% | No search |
| [25 ms](games-25.txt) | 512 | 217 / 41 / 254 | 46.39% | 42.87–49.90% | 25.001 / 25.004 |
| [100 ms](games-100.txt) | 1,024 | 480 / 79 / 465 | 50.73% | 48.17–53.29% | 100.001 / 100.002 |
| [250 ms](games-250.txt) | 1,024 | 509 / 72 / 443 | 53.22% | 50.77–55.67% | 250.002 / 250.002 |
| [500 ms](games-500.txt) | 1,024 | 528 / 82 / 414 | 55.57% | 53.23–57.91% | 500.003 / 500.002 |
| [1 second](games-1000.txt) | 1,024 | 549 / 88 / 387 | **57.91%** | **55.73–60.09%** | 1,000.004 / 1,000.002 |

**Primary test.** Commit `3defa4f` specified the one-second comparison before play. Its lower endpoint exceeded 50%. Guided won the two-game aggregate on 150 openings, tied 310 and lost 52. Zero scored 71.97% moving first and 43.85% moving second. Playing both colours mattered.

**Secondary comparisons.** ARENA won decisively when neither player searched. Guided was close to even at 100 ms. The first tested allowance with its full nominal interval above 50% was 250 ms. On identical openings, the gain from 100 ms to one second was 7.18 percentage points (paired interval +4.32 to +10.04). Both players got the extra time. This measures relative scaling. The precise crossover remains unknown. Secondary intervals have no multiple-comparison correction.

The frozen [Zero players](../championship/README.md) use different execution paths for Direct and Guided. The neural player uses the published weights with our [local PUCT implementation](../../neural/clocks.py) for timed play. These results apply to these implementations and this CPU environment. They do not establish performance against DeepMind's AlphaZero, against ARENA's own search implementation or on other hardware.

## What the clock measures

Each player received a fresh allowance on every turn. Earlier overrun was deducted from its next turn within the game. Search and selection used each process's CPU clock. The original timing boundaries exclude IPC, startup and board reconstruction. The Rust meter includes releasing its tree. The neural clock returns before Python releases the root. The shared machine ran other workloads. CPU time and wall time differ. The timed matches consumed about 12.92 CPU hours of measured play.

Zero's one-second median simulation count here was 811,922 versus 2,114 for ARENA. Repeated visits to terminal nodes count as simulations for both. The [separate replay study](replay/README.md) explains why raw counts can greatly exaggerate the difference in new computations. That breakdown covers the earlier pilot only.

## Design and audit

- Seed 247020 produced 512 distinct six-ply boards after removing mirrored and transposed duplicates, earlier benchmark starts, public solver openings and reserved parents. The 25 ms matches used the first 256. The reserve generator supplied exclusions only. All 256 reserved eight-ply starts remain unplayed and unsolved in this study.
- Each win scores one point, each draw half. For every opening we average the two opposite-colour scores. Intervals use 1.96 sample standard errors across opening pairs. [Changes](changes.csv) use differences on the common pairs. These intervals measure opening variation conditional on the tested run. They do not cover training randomness or repeated machine conditions.
- The [referee](../../scripts/cup-audit.py) replayed all 5,632 games on a separate grid. It checked the exact opening, every move, termination, colour assignment, points and clock records. The Rust rules independently confirmed each final outcome. The [score table](scores.csv) also records first and second seat performance and the distribution across pairs.
- Timed rows give milliseconds, game index, zero-based moves including the start, ARENA half-points, then simulations/CPU microseconds for each decision. ARENA moves first in even games. The direct row follows the [earlier transcript convention](../crossover/methods.md). No model updates were made.

## Reproduction

Use revision `3defa4f` for the pre-match inputs and the completed study revision for review scripts. The host ran macOS on arm64, Rust 1.98.0, Python 3.12.2, PyTorch 2.14.0 and NumPy 2.4.2. The checked-in games can be audited without downloading model weights.

```sh
python3 scripts/cup-audit.py
python3 scripts/cup-plot.py
python3 scripts/cup-visits.py results/clock-cup/replay
shasum -a 256 -c results/clock-cup/freeze.sha256
```

For a new run, install the [neural dependencies](../../neural/README.md) and use new output directories. The championship command can resume interrupted runs from completed opening pairs. Check the environment before resuming. Elapsed times, counts and moves may vary.

```sh
scripts/fetch-arena.sh --exam
python3 scripts/cup-openings.py
shasum -a 256 -c results/clock-cup/protocol.sha256
cargo build --release --locked --example meter --example challenge --example terminal_visits
python3 neural/cup.py work/cup-repeat --workers 12
python3 scripts/cup-audit.py work/cup-repeat
python3 scripts/cup-plot.py work/cup-repeat
python3 neural/recount.py work/pilot-replay
python3 scripts/cup-visits.py work/pilot-replay
```
