# Reproducing Zero XI

Use a disposable local checkout of the research branch rooted at the repository. No network, new teacher, opponent installation or external service is needed to inspect the evidence. Use Python 3.12 with assertions enabled.

## Lightweight replay

Open [Interference.html](Interference.html) directly from disk. Arrow keys walk from the full proposal to a singleton, the hindsight choice and the fresh panel. R resets. The second exercise toggles the selected address and shows the fourth panel. Try roots 257 and 6805. This is interactive replay of recorded measurements. No model is trained in the browser.

Run [Interference.ipynb](Interference.ipynb) from here or the repository root. The builder executes every cell using the standard library. In a disposable checkout verify checksums before and after rebuilding.

~~~sh
set -e
p=search-study/xi
(cd "$p" && shasum -a 256 --quiet -c SHA256SUMS)
python3 "$p/notebook.py"
(cd "$p" && shasum -a 256 --quiet -c SHA256SUMS)
~~~

## Full replay

Start with the [X native prerequisites](../x/reproduce.md) including X make.py and VI exam, X learn and X play binaries. Preserve all predecessor data. The scripts use local imports and paths from the repository root. Native reproduction needs the inherited Rust toolchain, Knotrail dependency build and NumPy as described there. The recovery bundle contains tracked source and data. It excludes ignored build directories, external dependencies and the resource monitor. Use one low-priority job at a time and pause if other workloads require resources.

~~~sh
set -e
p=search-study/xi
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 RAYON_NUM_THREADS=1
for job in build lattice xi_frontier xi_fresh
do
    nice -n 17 python3 "$p/$job.py"
done
nice -n 17 python3 "$p/xi_learn.py"
nice -n 17 python3 "$p/xi_qualify.py"
nice -n 17 python3 "$p/xi_stress.py"
nice -n 17 env PYTHONPATH="$p" python3 -c 'import xi_stress as s; s.last()'
for job in xi_check xi_address witness demo notebook
do
    nice -n 17 python3 "$p/$job.py"
done
(cd "$p" && shasum -a 256 --quiet -c SHA256SUMS)
~~~

By default existing learning checkpoints are reused. For a full acquisition replay, in a disposable checkout move results/autonomous/learn-*.gz into an empty comparison folder outside results before running xi_learn.py. Retain lock.json, which checks the regenerated records. Start with an empty work/xi for an uncached lattice. The evidence writer rejects different content. Compressed bytes depend on Python and zlib versions. Timing files preserve the original run and are skipped if already present. Optional browser check with Python Playwright and local Chromium uses CHROMIUM set to its executable and python3 search-study/xi/smoke.py.

## Reading the records

* Results use zero-based history h and lesson j. The interface uses lesson j+1. Root IDs start at zero in each panel. X diagnostic roots and private starts live in ../x/results/end.json.gz and lesson-H.gz. Random legal paths use the inherited VI sampler, six empties or alternating 16/24 placements, at least two legal placements, canonical symmetry exclusion at sampled roots. Shared ancestry and overlapping continuations are possible.
* lattice-H.gz contains ten offers. Bit i retains update i. Index mask means frozen, index 256+mask means refitted. Weights for refits are in mask order. Slot records are ID, input A, input B, gate index, gate ID and integer coefficient. Repeated coordinates sum exactly. Each wins entry is little-endian hex with bit i indicating a guaranteed win on root i. Each pairs character represents half-points across the two colours (0 through 4). Multiply its average by 25 to obtain percent score.
* frontier.gz has one record per offer. Each mode contains metrics in the order gains, losses, summed half-points, selected slots and effective nonzero addresses. Trade rows give the loss ceiling and nine pairs of mask IDs for budgets zero through eight. The first maximises gain and the second paired score. Minloss is null if no gain exists. Min_score_size records the fewest slots attaining the optimal score, independently of tie breaks. Full mask results reproduce the X guarantees. The direct opponent is the current incumbent.
* picks.json was committed before generating fresh outcomes. Fresh-H records are indexed by names. stress/all-H adds outcomes for all masks on the fresh roots, plus paired scores for empty and all frozen singletons. The survivor screen used all eight, independent of the original maximum and single picks. stress/last.json reports the next, third panel. address contains the fourth test, per-position worst-case outcomes, both-colour game paths and independent verification. The paired comparison of masks 19 and 255 uses the difference of their outcome vectors against the same incumbent.
* Autonomous records store each proposal, screen, accepted or held terms and native graph digest. The graph was reopened in separate processes and all action scores checked against compiled execution. Receipts and replayable inputs are retained instead of scratch repositories. Proof records pair exact per-action values with the chosen move and worst result for each fixed policy. trajectory.json counts recovered and genuinely new wins separately, relative to earlier steps in each history. Structural results count selected gated slots, not distinct gate parents.
* xi_check.py checked 719 policy instances across every offer including frozen and refitted masks against the original compiler, proof engine and paired games. It also replays autonomous paths. The adversarial traversal in X check_wins.py independently checks array rules on changed address roots, sharing compiled player scores. The demo and notebook repeat recorded outcomes. Both are separate from native recomputation.

## Costs and boundaries

Summing recorded CPU segments gives about 313 seconds. These include 62.3 s enumeration, 37.4 s locked confirmation, 60.0 s sequential proposals and graph checks, 13.1 s sequential exams, 72.9 s fresh enumeration, 15.4 s survivor test, 31.7 s final challenge and 19.8 s cross-check. Excludes setup, some root generation, reporting, UI tests, compilation, archival and earlier X teaching. No new teacher simulations were requested. Native trials ran serially under a low-priority group monitor, with pressure, 1 GiB RSS, 8 GiB free-space and competing-load safeguards. The bundle is a same-device recovery copy, not an independent off-device backup.
