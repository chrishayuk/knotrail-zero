# Reproduce Zero VIII

Use a disposable checkout containing the local VII and VIII evidence. Do not publish the databases. Python 3.12 and NumPy 2.4.2 were used. Run from the repository root with assertions enabled.

## No fitting

Open [Forks.html](Forks.html) locally. The first scene is a recorded replay. Use the arrow keys or the history selector. The second scene has a lesson slider. R resets both scenes.

The [notebook](Counterfactual.ipynb) uses the standard library alone and runs from the repository root or its own directory. It verifies the saved database hashes, checks all defences in the example using recorded native scores and recomputes the primary paired effects from moves. With NumPy installed, the following also audit archived games and exact first-action values and regenerate the presentation.

```sh
p=search-study/viii
python3 "$p/notebook.py"
python3 "$p/demo.py"
python3 "$p/audit.py"
PYTHONPATH="$p" python3 -c 'import reciprocal; reciprocal.report()'
python3 "$p/cost.py"
```

The optional browser check uses Playwright with Chromium installed, with CHROMIUM set to a local executable if necessary. Run `python3 search-study/viii/smoke_demo.py`.

## Native recovery and refitting

Use the [VI prerequisites](../vi/reproduce.md) and pinned source versions. On a clean copy with the recorded results, run these steps in order. Use one low-priority worker and pause under machine pressure. The local Mac run used the existing acquire/light.py wrapper with a 10 GiB free disk floor, a 1 GiB group memory pause threshold and a 240-poll deadline. Jobs checkpoint by history. Each complete history has a scratch cost record in work/viii. Use a fresh work directory for independent regeneration. No new downloads or external solving services are needed when dependencies are cached.

```sh
set -e
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
p=search-study/viii
nice -n 17 cargo build --release --lib --locked --offline -j 1
nice -n 17 python3 search-study/vi/prepare.py
nice -n 17 python3 search-study/vi/data.py
nice -n 17 python3 search-study/vi/follow.py past later
nice -n 17 python3 search-study/vi/economy.py split
nice -n 17 python3 search-study/vii/transfer/build_native.py
nice -n 17 python3 "$p/restore.py"
nice -n 17 python3 "$p/forks.py"
nice -n 17 python3 "$p/build.py"
nice -n 17 python3 "$p/develop.py"
nice -n 17 python3 "$p/selector.py"
nice -n 17 python3 "$p/examiner.py"
nice -n 17 python3 "$p/audit.py"
nice -n 17 python3 "$p/exchange.py"
nice -n 17 python3 "$p/reciprocal.py"
```

Restore uses complete saved repositories and replays the suffix. Forks also checks original fit and private-trial identity. Build assembles a separate lesson generator from the existing policy evaluator, stopping before the exhaustive proof routines. The supplied game, search teacher, learning operators, menu budgets, cross-fitting scheme and intervention rules are researcher choices. Exact evaluation only follows the study locks.

The scripts check deterministic files against existing content. Compression bytes and timing can be machine dependent. For fresh outputs, move only the copy of VIII results aside in a disposable checkout and start with forks before restore. Compare graph pins, candidate digests, moves and paired results separately from resource measurements. Do not remove prior studies. No external project is changed.

## Record guide

* results/before, original and without are gzip-compressed native repositories for history 9. A restored pin is a graph identity. The original VII working file was temporary.
* fork-h contains parent indices into the zero-weight imported terms, each matched suffix and the replay pin. selection.json stores predictors, private evidence differences and selected anchors. The row key is history plus parent index.
* develop-h and exchange/course-h contain teaching traces, accepted terms, observations digests and private trials. Every trace contains an opening path and two lists of chosen action, board bitboards and alternating legal moves and visit counts. Both active trajectories use the same random seed at a given ply. Copied trajectories are never generated a second time.
* on means AA, fixed means BA, own means BB, reverse means AB. The model origin is first and the supplier of subsequent observations second. The first study has no AB arm. In choices-h the values are legal-action indices. In exchange/moves-h they are absolute row-major squares.
* trajectories.gz and exchange/histories.gz store identities of gained, lost and recovered guarantees. Summary triples give means and lower and upper 95% confidence limits. Every games-h row stores legal paths following the corresponding o-h root. Each proof-h row gives minimax values by action followed by the chosen action and worst fixed-policy result by model.
