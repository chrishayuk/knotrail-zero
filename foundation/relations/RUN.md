# Reproduce the two tracks

From the checkout root, run `bash foundation/relations/verify.sh` with Python 3.12, clang++ and rustc. It checks the archived evidence, re-mines every bank, recompiles the conditional matcher and independent referees, replays the controlled examples, tests game outcomes, remeasures the scope and executes the notebook. It uses frozen solver grades and game logs. Optional `python3 foundation/relations/demo.py --browser` checks all 134 lines in offline Chrome with Playwright at two viewport sizes.

## Live replay

Start with the earlier [ABSTRACT setup](../abstract/RUN.md), the same Direct teacher trace binary, Python numpy and scipy and frozen external grader. The current recovery bundle includes experiment code and compressed JSON evidence. The compiled dependencies, external solver, and optional research worker are separate. Keep Python assertions enabled. From the root of the isolated worktree use a clean work/relations directory.

```sh
set -eu
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
p=foundation/relations
mkdir -p work/relations
python3 "$p/raw.py" c
python3 "$p/train.py"
python3 "$p/mine.py"
clang++ -O3 -std=c++17 -shared -fPIC "$p/join.cpp" -o work/relations/join.lib
python3 "$p/build.py"
python3 "$p/freeze.py" c
python3 "$p/compete.py" c sample
python3 "$p/compete.py" c
PYTHONPATH="$p" python3 -c 'import base,assess;assess.R=base.here/"results";assess.score(base.get("roots"),"relationsGrades")'
python3 "$p/measure.py"
python3 "$p/versus.py" c
python3 "$p/compare.py" c
python3 "$p/witness.py" c
python3 "$p/cold.py" c
bash "$p/verify.sh"
```

The trace executable work/disagree/trace regenerates the shallow labels when present. Otherwise the fitter reads their archived values. To force fresh grading, use an empty work/quiet/relationsGrades* cache. For the separate Learn replication set ADDRESSES to the REPRESENT 001–016 bin/addresses executable, then run `python3 foundation/relations/shared.py "$ADDRESSES"` and `python3 foundation/relations/shift.py "$ADDRESSES"`. Source generation and scoring remain within Zero. Original tactical clauses come from ABSTRACT's Learn receipt.

## Cold execution

From work/relations, check `shasum -a 256 -c consumers.sha256`. Extract the trusted consumers.zip in an isolated directory on this Mac. Keep the .pack files next to their corresponding databases. From that directory run

```sh
chmod +x target/release/relation
db=work/relations/3.db
pin=$(python3 -c 'import json,sys;print(json.load(open("pins.json"))[sys.argv[1]])' "$db")
printf '["435244201116",null,0]\n' | python3 -I player.py "$db" "$pin"
```

Expect zero-based 4 for the student, 2 for the conditional choice, followed by the active branch rows. Use mode 8 instead of 0 for the ranking experiment. Pass the returned commitment at the next turn of the same revision and game only. Only legal, nonterminal input is supported. The static matcher uses precompiled slot joins. The notebook, endgame referee and graphical replay are separate from execution.
