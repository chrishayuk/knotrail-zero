# Reproducing Zero IX locally

All evidence is private. Use a disposable checkout of this branch. Run from the root with assertions enabled. The browser demo works from disk. It replays recorded games and counts. Its twelve openings are lesson one, start zero per history. Step with arrows and use R to reset. The ten-lesson switch displays aggregate guarantees for any curriculum. This is an offline research exhibit.

## Lightweight verification

With Python 3.12, open [Experience.ipynb](Experience.ipynb) here or run the builder below. It executes all code cells using only the standard library. The notebook validates the three locks, replays the comparison from native proof records and allows changing the curriculum and selection policy. It reads archived game scores. For a legal reconstruction of every final score, use the audit commands below.

```sh
p=search-study/ix
(cd "$p" && shasum -a 256 --check --quiet SHA256SUMS)
python3 "$p/notebook.py"
```

With the inherited Python dependencies including NumPy 2.4.2, these commands reanalyse recorded evidence. The array-based checker independently solves the six-empty first-move labels. The selection functions replay stored histories to terminal disc counts. They never fit a learner.

```sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
p=search-study/ix
nice -n 17 python3 "$p/report.py"
nice -n 17 python3 "$p/diagnostics.py"
nice -n 17 python3 "$p/costs.py"
nice -n 17 python3 "$p/demo.py"
nice -n 17 python3 "$p/repeat.py" report
nice -n 17 env PYTHONPATH="$p" python3 -c 'import outcome_exam as e; e.summarize()'
```

Optional UI smoke test with Playwright and installed Chromium or CHROMIUM set to a local executable. Run `python3 search-study/ix/smoke_demo.py`. The recorded checks used headless Chrome offline at 1440 × 900 and 390 × 844.

## Native reproduction

[VI prerequisites](../vi/reproduce.md) and [VIII recovery](../viii/reproduce.md) apply. Use cached dependencies, a fresh work directory and the recorded VII and VIII inputs. The following reuses the prior results instead of rerunning the championships. Use a single worker, low priority and pause under pressure. The original run used a local wrapper based on search-study/acquire/light.py, a 10 GiB free disk floor, 1 GiB group RSS and a QLM pause threshold of 400% CPU. Split by command and resume via completed history markers. Markers under work/ix belong to one checkout and parameter set. The deterministic evidence writer compares existing files byte for byte. CPU records are environment specific and retained separately. Python, gzip, BLAS and Rust versions can affect exact serialisation or floating point results.

```sh
set -e
p=search-study/ix
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
nice -n 17 cargo build --release --lib --locked --offline -j 1
nice -n 17 python3 search-study/vi/prepare.py
nice -n 17 python3 search-study/vi/data.py
nice -n 17 python3 search-study/vi/follow.py past later
nice -n 17 python3 search-study/vi/economy.py split
nice -n 17 python3 search-study/vii/transfer/build_native.py
nice -n 17 python3 "$p/build.py"
nice -n 17 python3 "$p/recheck.py"
```

The short native check redoes four complete ten-lesson paths. It compares both fitted rules, regenerates evidence, reopens native graphs and checks offers, private trials, pins and scores. The route builder extracts inference without the solver. For the complete experiment in the same disposable checkout, run the following commands serially.

```sh
for script in curriculum choose qualify report costs exposure challengers diagnostics defences choose_outcomes outcome_exam
do
    nice -n 17 python3 "$p/$script.py"
done
nice -n 17 python3 "$p/repeat.py" choose
nice -n 17 python3 "$p/repeat.py" test
```

## Provenance and counting

The protocol was committed at b12624b, the primary model lock at 6d5a422, the follow-up plan at 2de0dc5 and first private selection at 40928e0. The repeat plan was recorded at cc6a3d0 and the second selection at 92ffcec. The code uses zero-based indices for histories, starts and lessons in receipts. Scores use suffixes 1 to 10 for completed lessons. The one resampled group, [1,6,6,0], replaced a short path across all methods using the next matching-depth start. The first three arms for history one were rerun. No completed history was dropped.

Every selected board was checked against an array implementation. All fresh arms used the same candidate start lists, even as their current policies diverged. The replay arm had different archived starts. The deduplication code excluded 470,161 inherited canonical states and extended this to 587,291 including the screened paths. It excluded 19,319 distinct path strings before selecting fresh panels. This is a root-level exclusion of the available predecessor sets and screened decisions. Shared game prefixes, subsequent play, ancestral training overlap and related positions remain possible.

Proof rows hold legal move/value pairs followed by the chosen move and fixed-policy worst outcome per model. Values are relative to the player to move. Full legal continuations for disputed guarantees can be re-enumerated with defences.py. The compact record retains a worst path and a terminal count. No solver value was returned to any learner. The native training code verified 4,342,042 action scores against compiled execution. A restarted process consumes frozen receipts or reconstructs a native block from the preceding learned terms. The underlying temporary graph databases are not bundled.

For recovery use the private local Git bundle outside tracked files. It includes this branch's reachable history and both championship tags. It omits unrelated refs, ignored work directories, local runtimes and dependency caches. An independent local clone verifies recoverability from disk. No off-machine backup is implied.
