# Replaying progressive acquisition

Use the isolated Zero worktree. Everything under results is local research material. The six verified 16-empty candidates comprise the RC1 family. [references.json](references.json) fixes the build at index zero and all comparison models, including the six-empty snapshots. The internal designation does not grant public authority.

## Inspecting the evidence

Python 3.12 and a checkout of this branch are sufficient for the following analysis. The independent scanner additionally requires rustc. All commands run from the repository root, with assertions enabled.

```sh
p=foundation/progressive
python3 "$p/analyse.py"
python3 "$p/diagnose.py"
python3 "$p/verify.py"
```

Run [WhenToPlay.ipynb](WhenToPlay.ipynb) from this directory or the worktree root. It uses the standard library to inspect the learned rules, change a permission and compare finishes using the recorded games. Select a history by its zero-based index. The offline results require no external models.

## Rebuilding the players and the trial

Use the pinned Learn alpha source, Rust, Python with NumPy and CPU PyTorch, and the original macOS arm64 engine inputs as specified in [DEPTH](../depth/RUN.md). Prepare the verified Othello executable under work/othello and the Edax evaluation file, single-task binary and neural opponent in work/depth/rivals. External models stay outside Git. Check hashes before play.

```sh
p=foundation/progressive
export CARGO_BUILD_JOBS=1 RAYON_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
bash foundation/alpha/build.sh
python3 foundation/novel/build.py
python3 foundation/depth/build.py o
python3 foundation/depth/freeze.py o
mkdir -p work/progressive
python3 "$p/protocol.py" o
shasum -a 256 -c foundation/novel/native.sha256
(cd work/depth/rivals && shasum -a 256 -c ../../../foundation/depth/results/external.sha256)
python3 "$p/play.py" o
python3 "$p/native.py" o
printf '\n' | work/depth/o-player work/progressive/0-16.txt
```

The engine takes a legal path in hex, two digits per move. The empty path is the initial board. The output is a zero-based decimal square index with A1 equal to 0. A pass is 64. The files ending in -learned.txt are threshold experiments, distinct from the RC1 baseline. Export takes effect on a snapshot, with later changes requiring a fresh export.

## Fresh and exact reproduction

The one-worker driver is `bash foundation/progressive/run.sh`. It is resumable at phase and match-block boundaries. Existing evidence is verified or reused. The root manifests in this checkout reproduce deterministically. To force all the teaching continuations and refits to match the original frozen purchase counts, run `python3 foundation/progressive/teach.py o --check`. The per-band .gz files must match byte for byte. Timing is a measurement of the original run and varies with host conditions. To recompute private choices and assessments at those same purchases, in a disposable copy set aside fit-*.gz and the numbered match and local assessment chunks. Keep the manifests, frozen hashes and teaching files, then run the driver. To test the whole purchasing policy afresh, in a separate disposable copy set aside the entire results directory and create an empty replacement. New CPU ratios may buy different quantities and change the corresponding control. The Edax engine can carry state between divergent paths. Restarting midway through Edax does not guarantee an identical table state.

To request a controlled stop, place a STOP marker under work/depth. Clear the marker before resuming. The pressure guard yields periodically. The receipts are independent of summary regeneration.

## File guide

* training.gz holds the 1,152 reserved paths in each phase and the 64 private gate starts per history. The 512 discovery roots precede 128 checks. Additional A-only purchases use the remaining 512 reserved roots in blocks of 32. Positions with a forced pass in the prefix are resampled. Each training root has at least two placements.
* teach-H-J.gz stores complete paths per action against A and a uniform opponent, independent second draws, acquired coefficients and decisions. clock-H-J.json records charged CPU, extra work, repeat diagnostic CPU and sampled peak RSS. H is history, J is phase. Charges are incremental over the same frozen RC1 starting point for all deployed alternatives.
* fit-H.gz contains the retained definitions, upstream pins, reopened scope views and each private game. Learn 0.2.0-alpha.1 issues lab-only acquisition and qualification records. The SET of private proposals cites the union of evidence and the inherited producer grant. Individual teaching tapes keep source and endpoint identities separate. The legacy lineage is incomplete. Qualification on disjoint games is performed by Zero. Neither a private grant nor a selected rule is a release approval.
* exam.gz specifies every fresh root. Panel JSON files map history and arm to the shared policy bank. The compressed chunks store root, both seats and each distinct post-opening move trace, signed result and changed action count. Handoff rows store the replacement suffix path including the original common prefix, result, length of prefix and early terminal flag. The head field is a direct game against RC1. Shared outcomes may appear in multiple summaries.
* Seeds and hypotheses are in [PLAN.md](PLAN.md) and [BOUNDARY.md](BOUNDARY.md). No exact solver, neural model or external engine participates in fitting. The ray scanner checks legal terminal paths and verdicts. It is separate from native player attribution and does not prove perfect-play outcomes.

## Follow-up controls

After the main comparisons the driver also runs the following commands.

```sh
python3 "$p/contrast.py"
python3 "$p/roles.py"
python3 "$p/once.py" o
python3 "$p/finish.py" o
python3 "$p/proofs.py"
python3 "$p/ablate.py" o
python3 "$p/explorer.py"
```

The first-change test and six-empty all-reply checks use the original panels. The opponent-source ablation reuses the same training histories and registered a third 256-pair examination after the main results. Single-role labels are doubled to maintain weight scale, with half the distinct role observations. The original teacher pricing stays frozen.

For offline review replace the ablation command with `python3 "$p/ablate.py" --review` and skip once.py and finish.py. Review uses archived intervention paths and checks the endgame proof trees with an independent Rust scanner. The scanner alone cannot reconstruct which player chose a move. The native comparison is a separate check requiring the original inputs.
