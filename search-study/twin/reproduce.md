# Reproduction and audit

Run from the Zero repository root on Apple silicon. This is a local research workload. Both games use fixed model files, distinct opening generators, an independent observations-only assessment step and a CPU-only opponent process. The live machine guard in [the earlier study](../iii/guard.py) uses nice 17, single-thread settings and suspension under other workloads. Use a single serial worker for reproduction.

## Prerequisites

* Use Python 3.12, NumPy, CPU PyTorch, rustc and Apple clang. Build the original Direct adapter via `cargo build --release --example challenge -j 1` and `cargo build --manifest-path championship2/Cargo.toml --release -j 1`. Retain the original model files and the Champions I and II results trees.
* Follow [III reproduction](../iii/reproduce.md) for the control, frozen ARENA input, native executable, neural/external.py inputs and clock exclusion list. See [ADDRESS](../address/reproduce.md), [INQUIRY](../inquiry/reproduce.md) and [VALUE](../value/reproduce.md) for the Othello port, prior scores, exact assessment, question executor and frozen model inputs. The fit reads Connect Four observations already archived in continuity/results. See [the five-cycle study](../intuition/README.md) for the shared inventor.
* External Othello sources are [Edax v4.6](https://github.com/abulmo/edax-reversi/releases/tag/v4.6), [Edax evaluation](https://github.com/abulmo/edax-reversi/releases/tag/v4.4) and the public [AlphaZero General Othello checkpoint](https://github.com/suragnair/alpha-zero-general/tree/master/pretrained_models/othello/pytorch). [Network definition](https://github.com/suragnair/alpha-zero-general/blob/master/othello/pytorch/OthelloNNet.py). No third-party binaries or weights are stored here. Verify hashes before loading. A changed upstream file needs a separate experiment.

```sh
mkdir -p work/twin/data
curl -fL https://codeload.github.com/abulmo/edax-reversi/tar.gz/refs/tags/v4.6 -o work/twin/edax.tar.gz
curl -fL https://github.com/abulmo/edax-reversi/releases/download/v4.4/eval.7z -o work/twin/eval.7z
curl -fL https://raw.githubusercontent.com/suragnair/alpha-zero-general/master/pretrained_models/othello/pytorch/8x8_100checkpoints_best.pth.tar -o work/twin/opponent.pt
tar -xf work/twin/edax.tar.gz -C work/twin
mkdir -p work/twin/edax-reversi-4.6/bin
tar -xf work/twin/eval.7z -C work/twin
shasum -a 256 -c search-study/twin/inputs.sha256
```

## Evidence review

```sh
run_guarded() { python3 search-study/iii/guard.py "$@"; }
study=search-study/twin
run_guarded python3 "$study/scorecard.py"
run_guarded python3 "$study/replicas.py"
run_guarded python3 "$study/reference.py"
run_guarded python3 "$study/endcheck.py"
run_guarded python3 "$study/c4fit.py"
run_guarded python3 "$study/build.py"
run_guarded python3 "$study/transfer_check.py"
run_guarded bash "$study/edax.sh"
run_guarded python3 "$study/othbuild.py"
run_guarded python3 "$study/ocup.py" check
```

Use a separate clean checkout for a fresh run. Direct the results and scratch directories to new locations as described below. Timings, residual clock balances and some Edax outcomes can vary between runs. Do not compare new clock games byte for byte to old ones.

```sh
export TWIN_RUN=replication
run_guarded python3 "$study/c4fit.py"
run_guarded python3 "$study/build.py"
run_guarded python3 "$study/othbuild.py"
run_guarded python3 "$study/ocup.py"
run_guarded python3 "$study/cup.py" fixed
run_guarded python3 "$study/cup.py" clock
run_guarded python3 "$study/transfer_check.py"
run_guarded python3 "$study/replicas.py"
run_guarded python3 "$study/reference.py"
run_guarded python3 "$study/endcheck.py"
run_guarded python3 "$study/scorecard.py"
```

A restarted match worker reuses completed Othello blocks and individual Connect Four pairs. Use one run ID per code and input combination. Cached pairs must never mix configurations. The default run refuses to replace a differing archived table. The evidence review requires the original guard configuration. The native timer uses process CPU on macOS.

## Records

* Connect Four records use arm, opponent, entrant simulations, opponent simulations, milliseconds, opening index, advancing side (0 means the entrant starts), doubled entrant score, zero-indexed complete moves then one simulations/CPU-microseconds pair per turn after the opening. The unmetered native Direct API emits logits only. Its recorded zero time is unavailable. Match logs for all fixed comparisons are in fixed.gz. Exam files follow the existing Pons order. Use neural/external.py's convention for optimal decisions.
* Othello records use arm (0 Direct, 1 Guided, 2 Value, 3 Champion, 4 Consolidated), opponent, opening or standard-seed index, entrant seat, doubled score, hexadecimal replay then simulation/CPU pairs. A byte of 64 is a pass. The first examination column is the replay to the decision. Five choices, five correctness flags and external move/outcome pairs follow. Othello externally controlled moves have no timing instrumentation.
* Search and solver executables are local scratch builds. The Rust programs are generated from the checked-in game and earlier port code with the minimal modifications in build.py and othbuild.py. Edax needed the same size-rounding helper for its aligned hash allocation that it uses for evaluation. The change only touches the downloaded source in scratch.

Run `bash search-study/twin/check.sh` under the guard for the combined evidence audit. The earlier-best fit uses ref-*.gz records in the same format as the Othello main games, with arm 0 mapped to history 1 only for those files. The replica files record index, fit, seat, doubled score and complete path. The reference and replica replays of fit 1 against UCT 100 and 300 must be identical. coverage.py checks that identity and counts each assignment once. The 93 main standings rows include all main ladder games. Confidence intervals on those rows are unadjusted.

Verification included Ruff, Rust formatting, scratch compilation and Clippy on the two generated Rust executables. Clippy flagged the earlier Othello port's manual lowest-set-bit expression. It remains unchanged. No production crates were edited. The two campaigns used at most two low-priority worker groups and no GPU. External opponent source, inputs, pair checkpoints and scratch executables currently occupy about 98 MiB under work/twin. The main game log includes the actual per-turn search counts and CPU costs for timed arms. Even a large simulation count can include many cheap terminal revisits.

From the repository root check the research archive with `(cd search-study/twin && shasum -a 256 -c SHA256SUMS)`. The input hash list is relative to the repository root.
