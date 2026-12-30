# Reproducing ACQUIRE and the Zero V graph tests

Run at the Zero root. Everything in this directory is research material. The graph archives are replayable local repositories including private trial branches. They carry no rights to publish a competition model.

## Offline-only reproduction

Use the pinned Knotrail release dependency (build with `cargo build --release -j 1`), Python 3.12 with NumPy, and a Rust toolchain with rustfmt and Clippy. The direct rustc invocation expects exactly one libknotrail rlib in target/release/deps. Save path separation matters. The scripts compare pre-existing immutable results, skip already fitted models and never replace different evidence. To refit, use a scratch checkout and copy only `lessons-*.gz`, `features-*.npz` and `seal.json` into an otherwise empty search-study/acquire/results. Cross-check the seal first.

```sh
s=search-study/acquire
mkdir -p work/acquire
run_guarded() { python3 "$s"/light.py "$@"; }
run_guarded bash "$s"/graph/build.sh
run_guarded python3 "$s"/offline.py
run_guarded python3 "$s"/native.py
run_guarded python3 "$s"/facts.py
run_guarded python3 "$s"/audit.py
```

The fitting processes use no board solver or live teacher. The Python move learner reads the stored features and visits. The Rust graph begins with separate columns for 263 input flags, counts and row lengths. The spatial experiment separately reconstructs ownership snapshots from the sealed paths and ignores all visits and selected moves. The saved repository alone plus the operation implementation suffices to resume each graph. All input generation for new boards still needs a compatible observer. See [the graph notes](graph/README.md).

The supplemental sensitivity run is `python3 search-study/acquire/reconsider.py DEADLINE` with a Unix time cutoff. Each of up to sixteen restarts uses the same three histories and fresh internal proposal seeds for the promoted, flat and untargeted arms. Stop before the next history at the deadline. Only complete numbered groups with a repeat marker enter the external comparison. Never select the strongest restart. CPU durations in fit JSON and physical database layout may vary. Compare canonical programs, scores, proposal logs and retained commit pins across machines. The SHA manifest checks the stored run itself.

On the original 16-core Mac the lightweight guard checks every two seconds, sets nice 17 and one CPU thread, disables GPU visibility, and pauses at elevated memory pressure, under 30 GiB free, above 6 GiB group RSS or over 400% reported CPU in QLM-named processes. At over 1,100% other CPU each worker runs on alternate checks, and above 1,250% on one in five checks. These sampled thresholds are scheduling aids. The live run started under the older III guard, then resumed under this guard with at most two research worker groups. Run serially for reproduction.

## Regenerating the teaching files and external tests

Use the Othello prerequisites from [the pilot](../twin/reproduce.md), including its three frozen VALUE fits, existing datasets and observation binaries, private Edax installation and Othello executable sources in work/twin/othello. Leave TWIN_RUN unset. No neural checkpoint, Connect Four match or external ARENA process is required for these experiments. The independent LP diagnostic additionally uses SciPy. The archive's earlier four-empty PERSIST examiner is used only after the spatial programs are frozen. For the historical comparison use the committed Othello pilot exam.

To regenerate the six sealed input files, run `teach.py` in a separate scratch checkout with the Othello prerequisites before offline fitting. The instrumented binary prints the root visits in legal order. One simulation initialises the tree and the remaining 99 visit edges. This is the only teaching stage. The fit indices correspond to the Othello pilot's matched Direct configuration for fit 0 and independently fitted equivalents for fits 1 and 2. Run the following after fitting, supplying the study shell variable and run_guarded function from above.

```sh
run_guarded python3 "$s"/diagnostic.py
run_guarded python3 "$s"/whole.py run
run_guarded bash "$s"/checkout.sh
(cd "$s" && shasum -a 256 -c SHA256SUMS)
```

The whole-game runner resumes at completed 16-opening blocks. To replay stored games without launching opponents omit `run`. The check script replays all stored paths, compares the graph decisions in competition with fresh native execution and verifies private and external traces. It does not restart teaching. Primary and supplemental results must be frozen before running holdout.py. To change the evidence or protocol, allocate a new results directory in an independent checkout.

## Additional graph controls

After the initial persistence archives have been trained, run these commands in this order. The second cohort follows the frozen review graphs. The stress script verifies that the three reviewed programs have identical terms and runs only one copy. It records legal paths, terminal enumeration counts, labels, predictions and any refutation witnesses. The shared grammar, replay and node intervention are documented in [the graph notes](graph/README.md).

```sh
run_guarded python3 "$s"/check_facts.py
run_guarded python3 "$s"/recheck.py
run_guarded python3 "$s"/compare_facts.py
run_guarded python3 "$s"/stress.py
```

For a direct rebuild from the committed evidence, run `run_guarded python3 "$s"/verify_replay.py`. This creates disposable repositories for history zero, removes the temporary teaching files, re-executes all six graph move variants and both chained persistence experiments and compares every offer and retained pin. It also regenerates all thirteen promoted six-empty checkpoints for history zero including the shared first pass. Run `run_guarded python3 "$s"/recover.py` to check the reversible historical substitutions. No historical branch or original archive is updated by either command.
