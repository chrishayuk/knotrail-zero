# Reproducing Zero X

Use the private local branch in a disposable checkout. Run from its root with assertions enabled. No publication or external services are necessary. [Judgement.html](Judgement.html) works directly from disk with arrows and R for reset. The demonstration is a recorded replay. It starts from history zero, where the deployed player was unchanged through the ninth opportunity.

## No fitting

Run the following with Python 3.12. The notebook builder executes all cells in a new namespace. A Jupyter server is optional. The first calculation reconstructs the original guarantees and the effects of either deploying or holding. Change the selected history or strategy. The notebook also recomputes conditional random adoption and examines the hindsight challenge.

```sh
p=search-study/x
(cd "$p" && shasum -a 256 --quiet --check SHA256SUMS)
python3 "$p/notebook.py"
(cd "$p" && shasum -a 256 --quiet --check SHA256SUMS)
```

With the inherited Python dependencies, including NumPy, run the recorded game analysis and checks. Use one low-priority process at a time. These checks read existing outcomes, and the independent array rules solve first-action values on the specified panels.

```sh
p=search-study/x
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
for job in opportunity metrics schedules costs demo
do
    nice -n 17 python3 "$p/$job.py"
done
nice -n 17 env PYTHONPATH="$p" python3 -c 'import confirmation as c; c.analyze()'
nice -n 17 env PYTHONPATH="$p" python3 -c 'import exception as e; e.report()'
```

Optionally run `python3 search-study/x/smoke.py` with Playwright and a local Chromium build. Set CHROMIUM to its executable as necessary. We tested offline desktop 1440 × 900 and mobile 390 × 844 with all fourteen cases. No website files are required.

## Native replay

Follow the [IX native prerequisites](../ix/reproduce.md) through IX build.py inclusive. Retain all inherited results. The tested environment used Python 3.12, NumPy 2.4.2 and a locked Rust toolchain with Clippy. Build in a clean local workspace with only one matching release Knotrail rlib, the VI qualification executable, VII transfer source, IX route executable and pinned earlier checkpoints. The Mac resource guard used one low-priority worker, no GPU, process-group suspension under pressure, a 1 GiB group RSS threshold and a 10 GiB free disk floor. Use separate work directories for independent runs.

```sh
set -e
p=search-study/x
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
nice -n 17 python3 "$p/make.py"
nice -n 17 python3 "$p/recheck.py"
nice -n 17 python3 "$p/check_wins.py"
```

The build copies the native code to work/x and adds a read of the already persisted private trial. It does not modify the underlying engine. Recheck rebuilds the complete demonstration history, repeats the transplantation and replays the second stream for that history. The verifier uses a separate array-board traversal of all changed deferred wins.

## Larger reconstruction

Use a new checkout with fresh work/x markers. Preserve the recorded files. Deterministic writers require equality if a result exists. CPU files are machine specific. The scripts below use the original sources and independently reconstruct the recorded objects. Checkpoints resume by completed history. Do not reuse scratch completion markers with changed seeds or inputs.

```sh
set -e
p=search-study/x
for job in inputs branches reconstruct external metrics check_wins splice timing followup schedules replicate confirmation exception costs
do
    nice -n 17 python3 "$p/$job.py"
done
```

The primary [plan](protocol.md) was committed at b9157c5, policy lock at d115529 and ranking lock at 25dac4b. The transplant and conditional timing menus were locked at 5d96cbd. The downstream replication was planned at 8f55a45 and locked at ef609b8. The additional exception was fixed at 9386eba. The order matters. Test games and exact values are never passed to the learner.

Each compressed file is JSON with fixed gzip timestamps. Receipt indices are zero based. The deployed policy after j lessons carries suffix j. An offer at index j carries the suffix +j. Reconstruct uses the origin index when a suspended block becomes eligible. Pins in study files refer to the native per-lesson repository. The stored material supports rebuilding those repositories. Live temporary databases and compiled scratch executables are not bundled.

Primary models are frozen before solver calls. New boards exclude known earlier assessment roots and selected predecessor training roots up to spatial symmetry. This is a root-level exclusion and cannot exclude all common prefixes or later transpositions. Repeated committees, source models and trajectories remain related. The two new sets of teaching labels used 23,040 UCT 64 positions each including the prediction checks. Differential comparisons pay for the same evidence within a history. Monitoring, reruns and private counterfactuals have additional costs.

The local Git bundle includes the complete reachable branch history and both championship tags. It does not contain other refs, ignored archives, dependencies or external research. A local restoration check cannot protect against loss of the same disk.
