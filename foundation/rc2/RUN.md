# Reproduce the two trials

## Read the archive

Run from the worktree root with Python 3.12, rustc and Git. No network access, live model or solver is required for these checks.

```sh
bash foundation/rc2/verify.sh
```

This recalculates scores, phase opportunity, first disagreement counts, coverage and intervals. It replays the recorded paths and bounded strategy streams using separate Rust implementations, checks credits and independently decodes Board 33 in Python. It also runs the notebook cells. Compare generated files with Git. Full adjudication of the original solver labels and native player attribution requires the original tools below.

Open [OneMove.html](OneMove.html) locally. Use right arrow four times, play the refutation with Next, or choose Challenge and play a Red column. The tree uses one-based columns, while the archived hex paths use zero-based columns. Run `python3 foundation/rc2/check_demo.py` with Playwright and installed Chrome for the browser checks. Open [Destination.ipynb](Destination.ipynb) at its location or the worktree root.

## Rebuild and run

Use the original macOS environment for the native clocks. Follow [DEPTH](../depth/RUN.md) and [progressive](../progressive/RUN.md) for the CPU-only NumPy settings, Learn alpha consumer, frozen Othello and Connect Four libraries, Foundation 1 executable and RC1 pins. Set RC2_ARENA to a directory containing work/iii/external and work/iii/external.bin matching [the native championship](../native-clock/inputs.sha256). Set RC2_PONS to the original crossover directory containing pons.json, 7x6.book and Pascal Pons solver source at d6ba50d8aaf2308c769d9bf2abd42d90f34baf41 in solver/. No third-party binaries or weights are included. Do not copy private inputs into versioned results.

For a new run use a disposable checkout with an empty foundation/rc2/results directory. With the existing records the drivers reuse complete shards or assert equality, and replay.py uses the archived simulation counts. New timing measurements will differ. The two training and qualification paths are independent. The example executes them serially to limit machine pressure. Keep assertions on. The pressure guard checks work/depth/STOP at batch boundaries. stream.sh optionally consumes new Connect Four bands as connect.py completes them.

```sh
p=foundation/rc2
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 RAYON_NUM_THREADS=1 CARGO_BUILD_JOBS=1
mkdir -p work/rc2
clang++ -O3 -std=c++17 "$RC2_PONS"/solver/{main,Solver}.cpp -o work/rc2/pons
python3 "$p/connect.py" c
python3 "$p/train.py" c
python3 "$p/examine.py" c
python3 "$p/opportunity.py" c
python3 "$p/ceiling.py"
python3 "$p/alternatives.py"
printf '32116525376226466622537\n3211652537622646662253757\n' | work/rc2/pons -a -w -b "$RC2_PONS/7x6.book"
python3 "$p/discs.py" o
python3 "$p/train.py" o
python3 "$p/examine.py" o
python3 "$p/confirm.py" o
python3 "$p/guided.py" o
python3 "$p/bank.py" o
python3 "$p/bank.py" o --repeat
python3 "$p/replay.py" o
python3 "$p/results.py"
python3 "$p/partition.py"
python3 "$p/read_confirm.py"
python3 "$p/audit.py"
python3 "$p/credit.py"
python3 "$p/credit.py" --repeat
python3 "$p/witness.py"
```

The two interactive solver queries are for comparison with example.json. The replayed streams use success against every legal opponent move, terminating on the first refuting branch. A cap of 100,000 own actions marks an unknown, never a loss. All tested streams resolved.

## Evidence and permissions

Each fit archive holds Learn 0.2.0-alpha.1 acquisition and qualification rows, the exact model bank, private choices, teaching or dependency pins, and a reconstruction pin. Fresh importer and reader processes reconstruct and compare the view. Bank choices are consumed from those views. Acquisition evidence refers to consecutive blocks of 64 ordered root paths per band, hashed by the established Zero JSON digest. Candidate definitions are grouped in experimental offers with conservative union ancestry. The full sets of training paths, private games and continuation tapes are separate. Scopes grant lab execution and teaching where declared. No release permission follows. The legacy history is incomplete. This is a consumer protocol, with ZERO supplying the rules, features, regression, decision to search, phase limits, schedules and statistical tests.

Connect Four uses independent seeds with no repeated or mirrored current root boards. The six-ply starts exclude dedicated opening manifests including Championship II and the native rematch. Older examination exposure and overlap between intermediate positions remain possible. The historical Pons panel has 112 direct or reflected root matches with this campaign's discovery or private starts. No solver labels entered training. The restricted result is in c-qualification.json under unseen. Opening phase includes the fixed initial board and a small sample at plies one and two alongside 96 roots at plies 3–7. The later five groups have 96 each. Random generation discards already terminal paths. Root distributions differ from the historical decisive examination and from actual play.

Each guided clock uses native thread CPU around decision execution, including model calls, search, clock checks and final selection. Python match administration, legal-path handling and dispatch are outside. Forced passes are free. The controller debits completed simulations including their small overruns, with at least two simulations in a requested search. Unused time cannot accumulate on the spreading controls. Late random triggers use deterministic draws and approximate the pilot rate. The simulator count replay checks actions and trigger decisions, not timing reproducibility.
