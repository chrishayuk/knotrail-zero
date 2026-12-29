# Evidence checks and resource accounting

[Findings](README.md) · [Reproduction](reproduce.md) · [Scope and checksums](freeze.sha256)

The campaign began at 12:51 UTC on 29 December 2026 on the local learning-regression branch, at 0cb3420 after e279a75. The earlier study remained intact. New source and observations are confined to research examples, scripts, isolated neural controls and this result directory. The experimental readout format is separate from the competitive player. There was no publication, deployment or external training service.

## Which parts were replicated?

| Check | Result |
|---|---|
| Clean primary rebuild from source and earlier local inputs | Identical features, learned rules, initial and refitted scoring bytes |
| Independent fresh trajectory generation and solver labelling | Identical 10,717 identities and outcome records |
| Rebuilt primary interpreter | All 36,496 recorded decisions matched, including secondary panels |
| Rebuilt complete-strategy report | All 855 primary records matched |
| Rebuilt six-ply championship | Both 1,024-game transcripts matched byte for byte |
| Independent Python array implementation of primary | 150,038 float32 score bit patterns matched for the plain and gated scorer |
| Neural comparator implemented again with NumPy and float64 | Every one of 21,434 fresh choices matched, including reflections averaged at inference |
| Autonomous reconstruction from visits and random games | Two-ply sample, program and student bytes matched. All 41,490 student decisions in 4,096 games matched |

These are reproducibility checks on the same machine, with fixed earlier inputs. They do not increase statistical sample size. The clean reproduction used a different build directory. Two earlier attempts exposed a build dependency on the generated opening file and a closed subprocess when moving to the second opponent. The runner now generates openings before compiling and opens a new player for each match. The successful run included both corrections. The broader serial command in [reproduction](reproduce.md) is provided to replay the separate study batches.

### Fingerprints from the clean run

| Artifact | SHA-256 |
|---|---|
| Matched supervised evidence | `3640070325b0c921ec5abc8b387283335df2fd8450c95ea2a93e279fa6432d3f` |
| Primary scorer | `17fd0bc12d24d4e56514add89a58105a2e2f813212d443edd29cc9067f46dc25` |
| Primary prefix | `7bf85f7533de4937402ed9439fac215c8a0115b1d4aa1274da17e5fd12618db1` |
| Fresh outcomes | `89f8bc2a735ef1c2de514322ed5856b0c3145bd83d54da4014b35f4e4eb29d12` |
| ARENA transcript | `54ee0912234668243c56424a78948ab8fe2c518c6301706cdef348d610d16148` |
| MCTS transcript | `8bce24dcea376bdfb768ff1e0c31a8de97023b208de833e0329aa4499cca1128` |

The independent [neural replay](../../neural/represent2_replay.py) checks 71,382 oriented action masks and their 437,804 better-versus-worse pairs. It builds the occupancy planes directly from columns, folds batch normalisation into convolutions and evaluates matrix products without PyTorch. The [autonomous replay](../../scripts/represent2_transfer_check.py) reconstructs both sets of shapes separately. Its scorer fingerprint is `bc62dff516e3bddc3fbae4d2bb593c6e71e8e9be4f1d98b773816a9d058e6fa8`. The filter fingerprint is `eef71d4cace0cac3b4f21a3e6a299739c11d99b7156645fc0b34ef41eca1d7ac`.

## Evidence integrity

* The local audit validated 701 ledger entries, including repeated references and earlier work files. The three opening panels were disjoint by six-ply board identity after reflection. The earlier [reservation](../crossover/reserve.sha256) was unchanged. Reservation keys were used solely for exclusion. The primary fresh collector also excludes the old training paths, development positions, public boards and mirrors. Subsequent match decisions can transpose into training, as reported separately.
* Across 154 archived player and opponent combinations, the independent bitboard referee checked 157,696 game records from the supplied starts to the terminal position. These include reused controls and repeated positions. The primary inference uses just 512 opening pairs. It does not treat the full archive as independent games.
* The audit checked 106,020 strategy records, including repetitions, and replayed all 29,045 recorded refutations for legality and terminal result. A separate depth-first evaluator agreed with the breadth-first verifier on all 10,260 root and player combinations for [12 selected players](verification.csv). Replaying a legal losing trajectory alone cannot establish which moves a policy would have taken. The policy rebuild and the second verifier address that limitation for their respective subsets.
* The [opening counts](fresh-counts.csv) support reconstruction of all 260 reported [fresh intervals](fresh-intervals.csv) without solver labels. The local check regenerates these counts from the actual moves and labels. Match estimates use paired colour means. An early indexing bug affected four secondary aggregate rows in [contrasts](contrasts.csv). Commit 6e3b74a bound these comparisons to the named players. No games, model selection or primary comparison changed. The independent check recomputes the published averages from the transcripts. A duplicate heading in the turn audit was also disambiguated.
* The [execution check](schedule.csv) compared 4,712,232 score bit patterns across eight players. Its repeated timing boards count toward the execution test only. The independent [inspector test](../../scripts/represent2_browser.py) checked seven viewport widths, four interventions, six continuation steps, ten curve markers and nine cost rows in local Chrome.

## Test and resource record

On arm64 macOS the toolchain was Rust and Cargo 1.98.0, Python 3.12.2, NumPy 2.4.2, PyTorch 2.14.0, Ruff 0.14.4 and Playwright 1.51.0. The Rust unit, binary and integration run passed 134 tests. The research example binaries passed a further 19 test executions, some containing shared test code. All 16 Python tests passed. Formatting, scoped strict Clippy, Ruff, Bash syntax and whitespace checks passed. Recheck with

```bash
cargo fmt --all -- --check
cargo test --offline --locked -j1 --release --tests --bins -- --test-threads=1
study=(--release --locked --offline -j1 --lib --example relations
       --example relations_panel --example relations_distribution
       --example relations_horizon --example relations_filter --example relations_self
       --example relations_audit --example relations_schedule)
cargo test "${study[@]}" -- --test-threads=1
cargo clippy "${study[@]}" -- -D warnings
PYTHONPATH=scripts:neural OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
  python3 -m unittest discover -s scripts -p 'test*.py' -v
ruff format --check scripts/represent2*.py neural/represent2*.py scripts/test_represent2.py
ruff check scripts/represent2*.py neural/represent2*.py scripts/test_represent2.py
bash -n scripts/represent2-study.sh
git diff --check 0cb3420 HEAD
```

The research used low-priority batches and one Cargo build job. The main neural fit used four threads, recording 1,315.61 process CPU seconds over 24 epochs. The primary relational fit consumed 49.56 child CPU seconds with a recorded high-water mark of 746,389,504 bytes. A pooled self-play fit recorded 1,207,664,640 bytes. These are per-run child resource measurements, potentially cumulative within a driver. They exclude the resident memory of the rest of the Mac. There were zero reported swapouts at the final resource check.

At write-up the new tracked evidence occupied about 20 MiB, fitted models and working records 590 MiB and three separate reproduction directories a combined 789 MiB. The existing shared Cargo target directory occupied 643 MiB including other builds. A further clean archive check uses temporary scratch. System disk availability was about 222 GiB, with other workloads active. The change in system free space cannot be attributed to Zero. No previous results or reproduction directories were deleted.
