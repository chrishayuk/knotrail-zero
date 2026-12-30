# Reproduce CONSUME

Work from the Zero repository root on an Apple silicon Mac. The four HTML exhibits are self-contained files. Open them locally. The pages replay saved measurements. Recomputing the interventions requires the scripts below.

## Experiment index

| CONSUME | Question | Evidence to open first |
|---|---|---|
| 001 | Did coverage survive on the same positions? | [Earlier programmes](results/coverage.csv) and [relearned table](results/new-coverage.csv) |
| 002 | Could hindsight choose better from the available moves? | [Optimal decisions](results/external.csv) and [complete strategies](results/strategy.csv) |
| 003 | How far does simple repetition get? | [Paired initial matches](results/uct.csv) |
| 004 | Can a player use the acquired programme? | [Consumer comparisons](results/library.csv) |
| 005 | Does equal ordinary growth work as well? | [Fixed number of terms](results/larger-0.csv) and [equal attempts](results/depth.csv) |
| 006 | What changes if a single discovery is disabled? | [Permanence interventions](results/interventions.csv) and [individual consumer](results/single-games.csv) |
| 007 | Can a consumer inform another discovery? | [Learned dependencies](results/discovery.csv) and [reachable examples](results/graph-cubes.csv) |
| 008 | Do later revisions preserve earlier wins? | [Acquisition and losses](results/course-end.csv) and [new fits](results/replica-proof.csv) |
| 009 | Can the same acquisition operation process another game? | [Connect Four agreement](results/c4.csv) |
| 010 | Can learning continue using the saved graph alone? | [Compact checkpoints](results/restart.csv), [isolated restart](independent.py) and [alternative branches](reopen.py) |

The [initial protocol](protocol.md) fixes the original comparison. [Replication](replication.md) and [testing later dependencies](nesting.md) describe follow-ups motivated by earlier outcomes.

## Quick integrity and independent restart

The manifest and the structural audit need the local evidence plus Python 3.12. The optional games audits replay the three ablation, stage and teaching panels (479,232 games) and the final comparison (393,216 games) using the separate Python rules implementation in the repository. The final audit compares every result with its archived byte and recomputes paired estimates for the combined opening population. Use assertions throughout. Do not run Python with optimisation enabled.

```sh
set -eu
s=search-study/consume
(cd "$s" && shasum -a 256 -c SHA256SUMS)
python3 "$s/audit.py"
mkdir -p work/iii work/consume
guarded() { python3 search-study/acquire/light.py "$@"; }
guarded python3 "$s/audit.py" --games
guarded python3 "$s/audit.py" --final-games
```

For the restart, install Rust with Clippy, Python and NumPy. Build the repository's existing Knotrail dependency. Use a clean release target with precisely one libknotrail rlib. The small checkpoint test needs neither the original teacher nor a working competition player.

```sh
guarded cargo build --release --lib -j 1
guarded python3 "$s/build.py"
guarded python3 "$s/independent.py" --stream 1
guarded python3 "$s/independent.py"
guarded python3 "$s/reopen.py"
```

The additional reopen check replays both six-round alternatives from each of three stalled checkpoints. The independent check works as follows. Each stream starts from the compressed checkpoint, runs three rounds in an empty directory and copies only the updated database and executable into another empty directory. It runs three more rounds in fresh processes. The harness reads expected output only after learning. It checks every printed proposal and pin as well as all resulting term definitions. This tests file sufficiency under ordinary execution. It is not an operating-system access sandbox.

## Full regeneration

Use a separate local checkout for full regeneration. Retain earlier studies' immutable results in that checkout. Follow the upstream [USE](../use/reproduce.md), [PERSIST](../persist/reproduce.md), [VALUE](../value/reproduce.md), [TWIN](../twin/reproduce.md) Othello and [ACQUIRE](../acquire/reproduce.md) instructions for the initial observer, existing model files, assessment executables and graph operations. The third-party Edax executable and its evaluation are external dependencies for the rivals panel only. No new neural training or Connect Four tournament is required. The transfer reads CONTINUITY archives. Install the Python dependencies of those studies, z3-solver 4.16.0, and Playwright with Chrome or Chromium for the browser test.

Keep the existing results in the original checkout. In the disposable checkout move the copy of `search-study/consume/results` aside before the full run. Some scripts skip existing results, while others check exact equality. A partial cache without the corresponding work databases is insufficient. Do not overwrite an earlier study or attempt a refit in the evidence directory. Check that the new checkout has the same model inputs and the same original Rust adapter source. Build with one worker. The guard uses system pressure and process information on macOS. It sets a low priority, restricts math libraries to one thread and pauses under competing workloads.

```sh
set -eu
s=search-study/consume
mkdir -p work/iii work/consume work/acquire "$s/results"
guarded() { python3 search-study/acquire/light.py "$@"; }
run_step() { local step="$1"; shift; guarded python3 "$s/$step.py" "$@"; }
guarded cargo build --release --lib -j 1
guarded bash search-study/acquire/graph/build.sh
run_step build
run_step coverage_v
run_step node305
run_step lessons
run_step train 0 1 2 3 4 5
run_step fast
run_step parity 6
run_step transport
run_step matches
run_step external
run_step rivals_v play
run_step larger play
run_step mechanism play
run_step more
run_step strength
run_step strong_games play
run_step transfer_v
run_step evolution run
run_step ancestry
run_step validate_node run
run_step validate_node run games
run_step simplify
run_step fold
run_step rebuild 0 1 2
run_step catalog
run_step extension_games play
run_step disentangle
run_step certificate
run_step restart
run_step independent
run_step functional ablate play
run_step functional stages play
run_step ladder 300 play
run_step ladder 1000 play
run_step curriculum
run_step functional lesson play
run_step course_end
run_step depth fit
run_step depth play
run_step wide fit
run_step wide play
run_step plateau fit
run_step plateau play
run_step replicate_fit record
run_step replicate_fit
run_step reopen
run_step replicate_eval export solve play
run_step nested run
run_step longplay prepare 0
run_step longplay 1
run_step longplay report
run_step timing archive
run_step compile_v time archive
run_step compile_v time
run_step cubes
run_step difference
run_step graph_cubes
run_step scale
run_step decision
run_step size_replay
run_step browser_test
run_step audit
run_step audit --games
run_step audit --final-games
```

Use Bash for the shell function above. The longer matches are split into archives. Reissue the same command after interruption to fill missing complete batches. Keep a fresh run separate if any of its inputs change. `timing.py` without `archive` writes a separate measurement. Timing, compressed sizes, SQLite page layout and operating system measurements are machine dependent. Compare logical graph pins, learned tables, visits, programmes, moves, complete paths and statistics. Reproduce timing separately on the intended hardware.

## Source checks

```sh
export RAYON_NUM_THREADS=1
ruff format --check "$s"
ruff check "$s"
rustfmt --edition 2021 --config skip_children=true --check "$s"/*.rs
guarded python3 "$s/build.py"
```

The graph build invokes Clippy with warnings denied before invoking rustc. The isolated research binaries use generated entry points under `work/consume`. The Rust crate itself contains no changes for this experiment.
