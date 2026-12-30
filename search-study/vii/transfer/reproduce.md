# Replaying the Zero VII studies

Everything here is local research. Run in a disposable copy on the same branch. Commands assume the repository root, Bash, assertion-enabled Python 3.12, NumPy 2.4.2, Rust 1.98 and macOS for matching resource units. Keep one CPU worker, run at low priority and yield to other work.

## Read the frozen results

Study w is withdrawal and r is reopening. The audit verifies the fit hashes and reconstructs each legal continuation through the independent Python board. It checks every first-action value on each endgame against an array-based exhaustive evaluator. The full contingent-policy proofs require the native examiner. No teaching or native builds are needed for the audit.

```sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
p=search-study/vii/transfer
nice -n 17 python3 "$p/report.py" w r
```

The fitting histories contain the packed input digest, the pre-trial graph pin, score digest and private loss in each block, followed by the offers, three private revisions, selected branch and cumulative terms. A selected index of 99 means hold. Each term stores its node ID, two signal numbers, optional earlier activation index (−1 if absent), parent ID (0 if absent) and coefficient in millionths. Node numbers are local to one graph. The source graph uses its original numbering and the import starts at 4000. Zero-weight parents can still be read as conditions.

In each study folder, o-h records the legal opening path and two side-relative bitboards. Game rows alternate seats with the same starting board. Each hex byte gives a row-major move or 64 for a pass. Proof rows store alternating legal actions and perfect outcomes, then the selected action and worst continuation outcome for each tested policy. The latter holds the policy fixed against all replies. Entry is the underlying scorer before any transferred or new weights.

The summary arrays are mean, lower and upper paired-history 95% limits. Measures other than score are counts per history. In w the comparison for changed, better and worse is none.off. In r these compare a promoted model to its own link release and the other variants to flat. Better and worse refer to first-move minimax outcome. Lost and gained compare guaranteed win identities to entry. Four-name contrasts subtract the second difference from the first.

## Rebuild from archived observations

Follow the [VI build requirements](../../vi/reproduce.md). Keep all VI results. In the disposable copy only, use a fresh work directory. The separate screen uses the same compiled activation evaluator as assessment, in scores mode on discovery rows only. No outcome evaluator is used during learning.

```sh
set -e
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
p=search-study/vii/transfer
nice -n 17 cargo build --release --lib --locked --offline -j 1
nice -n 17 python3 search-study/vi/prepare.py
nice -n 17 python3 search-study/vi/data.py
nice -n 17 python3 search-study/vi/follow.py past later
nice -n 17 python3 search-study/vi/economy.py split
nice -n 17 python3 "$p/build_native.py"
nice -n 17 python3 "$p/fit.py"
nice -n 17 python3 "$p/screen_parents.py"
nice -n 17 python3 "$p/promote.py"
nice -n 17 python3 "$p/evaluate.py" w r
nice -n 17 python3 "$p/report.py" w r
nice -n 17 python3 "$p/lineage.py"
```

Writers refuse to replace different deterministic evidence. Keep the archived references to check replays. For clean timing records, move the copy of this study’s results aside before the first fit and regenerate from scratch. The fitted models, stored priority orders, moves and margins matter for scientific comparison. Floating-point screening ties and compressed file bytes may depend on platform. Native database files are temporary. Each block launches a fresh process with a persisted graph and no teacher. To reproduce an intervention, rerun the study from its retained input and compare pins, score digests and child terms. No need to retrain the Othello base models.
