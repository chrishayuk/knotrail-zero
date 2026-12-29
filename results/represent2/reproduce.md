# Reproduce the representation study

All examples below run at the root of this Zero checkout. Use a clean checkout of the study commit for exact reproduction. Keep Python assertions enabled. No upload, engine change or model installation is involved.

## Check without fitting

```sh
bash scripts/represent2-study.sh verify
```

This uses Python 3.11 or later and the standard library. It checks the [manifest](freeze.sha256), tracked experimental ledgers, game legality, outcomes, matched openings, paired estimates, proof records and counterexamples. It needs neither fitted models nor an opponent. The [interactive inspector](inspect.html) opens directly from disk. The HTML contains the data for its examples.

For a checkout with the original local data and generated diagnostic weights, also run

```sh
python3 scripts/represent2_integrity.py local
```

That command checks the work files in the ledgers, earlier study locks and the disjoint populations. The reserved 256 positions are used only via the earlier exclusion mechanism. They are never presented to players for assessment.

## Rebuild the primary result

The archive of tracked files deliberately excludes the fitted diagnostic weights, external opponent and solver. Restore the earlier local directories under `work/` before training. The prerequisite studies are [privileged teacher](../privileged/README.md) and [first representation study](../represent/README.md). Their preparation scripts are [privileged-study.sh](../../scripts/privileged-study.sh) and [represent-study.sh](../../scripts/represent-study.sh). Use the same underlying histories and verify their locks. The four required directories are

| Directory | Contents used |
|---|---|
| work/zero-iii | Original training trajectories with Guided visits |
| work/privileged | Solver outcome matrices, holdout and earlier diagnostic policies |
| work/represent | Original examples, tables, refitted readouts and neural controls |
| work/crossover | Independent ARENA weights, public benchmark, solver and opening book used by the solver |

Use the cached Rust dependencies for Cargo.lock, Python 3.12 with NumPy and CPU PyTorch, Bash, Git, tar and shasum. See [validation](validation.md) for versions. The timings and resource scripts target macOS. From the original checkout run one mode at a time.

```sh
nice -n 12 bash scripts/represent2-study.sh replicate
```

The [runner](../../scripts/represent2-study.sh) creates a new ignored directory under `work/represent2-reproduction-*`, extracts the study source from local HEAD and links the four previous input directories. It does not copy this run's fits into the new environment. It checks prior locks, reconstructs the opening stream, builds the binaries offline with one Cargo job and executes the [primary reproduction](../../scripts/represent2_repeat.py). It compares the two readouts, rules, independent examination identities, fresh labels, all primary choices, proof records and both complete match files. The final line should be `matched primary from source through both match files`. The printed sandbox directory retains the rebuilt player and interpreter. The `prepare` mode stops after compilation.

For a serial rerun of all study stages and the deterministic artifact comparison, use

```sh
nice -n 12 bash scripts/represent2-study.sh full
```

This is a long run. Keep several GiB available and retain the original directories until all comparisons finish. The complete study was run as separate batches. The single-command clean reproduction was exercised for the primary path. The full serial wrapper has not been exercised in one uninterrupted run. Its last step compares stable outputs and omits machine-dependent timing columns or files. Different floating-point kernels and hardware can affect fit hashes. A mismatch merits investigation before accepting a replication.

## Query a player

The following commands run in the **original** checkout with local fits, or in a reproduction directory with the corresponding stage complete. Each line contains a legal nonterminal sequence of zero-based columns, one character per move. The output is a zero-based column. These examples all give 3 on both boards. The primary command also works in the primary-only replica.

```sh
bin=target/release/examples
lab=work/represent2
printf '%s\n' 061625 06162 | "$bin/relations" play \
  "$lab/large-six.diag.initial" share "$lab/gate-spread-0.rules"
printf '%s\n' 061625 06162 | "$bin/relations_schedule" play \
  "$lab/mixed.diag.initial" "$lab/gate-mixed-0.rules"
printf '%s\n' 061625 06162 | "$bin/relations_filter" play \
  "$lab/renewal/compact-mixed.diag.initial" f/1010101/1020408 \
  "$lab/renewal/307120-1024-fit.rules" filter
```

The first two players are privileged. The third is the self-play student. The shape identifiers are the output of its discovery step in [renewal.json](renewal.json). For the other fits read [roster.json](roster.json) and the [architecture definitions](../../scripts/represent2_fit.py). The examples are standalone research interpreters. Do not copy their weights into a competitive player.

## Additional independent checks

After the full study, with the work files present, use

```sh
export PYTHONPATH=scripts:neural
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
nice -n 12 python3 scripts/represent2_replay.py
nice -n 12 python3 neural/represent2_replay.py
nice -n 12 python3 scripts/represent2_transfer_check.py
```

The first interpreter reads primary weights into NumPy and compares score bits. The second uses only NumPy to reconstruct neural decisions at higher precision and checks solver masks for both orientations. The last refits the compact scorer from pooled visits, rediscovers its shapes, recalculates two-ply targets from the first random stream and relearns its filter. It reconstructs the autonomous choices in four match transcripts. The raw visits and sampled games are inputs to that check. Full generation is in the serial runner.

## Reading the evidence

The [main report](README.md) links each claim to tabular results. [Methods](methods.md) defines the representations and bounds. The [selection protocol](protocol.md), [examination](examination.md) and [frozen roster](players.sha256) distinguish the primary contrast from later analyses. The [preservation argument](proof.md) is specific to the tested programs. The [learning table](learning.csv) is the starting point for comparisons. Missing entries mean the corresponding evaluation did not run. A match transcript stores both sides in opening order with the student second on even record indices, counting from zero. In its outcome string, 0 denotes a student win, 1 a draw and 2 an opponent win.
