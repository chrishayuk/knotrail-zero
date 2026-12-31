# Reproduce the teacher trial

## Offline audit

From the worktree root run `bash foundation/teachers/verify.sh` with Python 3.12 and rustc. The audit independently replays 28,928 complete games through the grid referee, recomputes intervals and overlap counts, verifies historical classifications from recorded actions, rebuilds the teacher opportunity counts, checks the inspector and executes the [notebook](Teacher.ipynb). The additional browser test is `python3 foundation/teachers/witness.py browser` with Chrome and Python Playwright. No credentials or service required.

## Run a student without the training environment

The separate local work/teachers/teachers.zip contains 36 databases, pins and generic macOS runtime files. Verify SHA-256 132210c729f6e7ba6162f9e05604744f7ab749d27e37173bb0fc89db40a12e9b and extract into a fresh directory. For the depth-12 student at example 401 run

```sh
chmod +x target/release/zero-gap target/release/inspect
db=work/teachers/deep0.db
pin=$(python3 -c 'import json,sys;print(json.load(open("pins.json"))[sys.argv[1]])' "$db")
printf '154005545443333\n' | python3 -I runtime.py "$db" "$pin"
```

Expect zero-based 3, displayed as 4. Use ten0.db for the nominated student. Choices are zero-based column digits. Only use trusted local archives. All 36 extracted players were reloaded separately in an isolated directory. The 6 nominated players also reproduced 75,217 decisions from their fresh internal and external games. The original binary archive hash is local to this build.

## Live experiment

Use a disposable checkout. Follow the [previous prerequisites](../gap/RUN.md) for the frozen original build, Rust/Core, the independently supplied Learn alpha source and the RC2/Direct libraries. The original graph can be taken from work/gap/graphs.zip by extracting work/gap/museum and writing its museum pin from pins.json into work/gap/pin without a newline. The test harness uses the existing target/release/zero-gap, work/gap/policy.lib and work/direct/train. Set RC2_ARENA to the directory containing cup-c4 and work/iii/external with its weight file matching [these hashes](../native-clock/inputs.sha256). Set DIRECT_BOOK for work/rc2/pons. No external model or solver data are supplied to training. Build with Apple clang, Rust and cached dependencies.

From the root with work/teachers initially empty, retain the committed receipts for their budget cutoffs and pin checks. Run sequentially so graph packaging never races open database handles.

```sh
set -eu
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
t=foundation/teachers
bash "$t/build.sh"
for job in test_teachers more long_class distil students strong transfer signals reached mechanism package retrain; do
  python3 "$t/$job.py" c
done
bash "$t/verify.sh"
```

CPU-dependent cutoffs were measured in blocks on the first run. Reproduction uses the exact position counts recorded in fit0.gz through fit5.gz and compares training hashes. Re-running on the same work directory resumes completed blocks. Use a separate empty scratch directory for a cold reproduction. A work/teachers/STOP file requests a stop at the next supported block boundary. The training replay command `python3 foundation/teachers/retrain.py c` independently regenerates build zero, fits the nominated policy, reinstalls its graph and checks the 256 internal games against frozen Direct.

The [results](results/) directory holds compressed JSON, summaries and timings. Teacher games use the same 256 roots for each recipe. long.gz uses those same roots in the same order. hold.gz and external.gz hold separate student panels. For every root the first game gives Zero the first turn, the second game the other seat. Each suffix is followed by the result from Zero's perspective. The graph receipts record ancestry, manifests and development games. replay files describe static choices on the original player's trajectories. The solver archive in reached.gz is used for diagnostics after model decisions only.
