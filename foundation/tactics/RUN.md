# Replaying tactical proofs

From the repository root, run `bash foundation/tactics/verify.sh` with Python 3.12, rustc and clang++. This rebuilds the independent referees, checks 30,720 games, verifies 85,057 argument occurrences including repeated contexts and plan suffixes, checks 1,674,696 reply branches, and recomputes reported counts from the archived choices and grades. It checks the demonstration and executes the notebook cells. Optional `python3 foundation/tactics/demo.py --browser` exercises the 472 reply lines offline in Chrome with Python Playwright at 390×844 and 1440×900.

## Standalone graph

The untracked local work/tactics/tactics.zip contains the six pinned graphs and generic macOS executables. Its local SHA-256 is fe8e33281426ef1b7443ec688d0a2a08052bb5e3fff0459f60985ed106ae30f1. Check with `shasum -a 256 -c tactics.sha256` in that directory and extract the trusted archive separately. From the extracted folder run

```sh
chmod +x target/release/tactical
db=work/tactics/5.db
pin=$(python3 -c 'import sys,json;print(json.load(open("pins.json"))[sys.argv[1]])' "$db")
printf '403331021256660453\n' | python3 -I direct.py "$db" "$pin" compose
```

Expect 00215 in zero-based columns. The first digit is the played move. Each subsequent pair gives an expected opposing block and the following committed move. On a later input, append a space and the remaining plan after consuming the matching block. Drop the plan on a mismatch. The commitment belongs to the game session. New games always start without one.

## Live rebuild

Use the [prior prerequisites](../disagree/RUN.md) in an isolated checkout. Include the old frozen graph, the training inputs, work/disagree/static.lib for the historical sampling helper, the external experimental Learn dependency under work/alpha-learn and cached Rust dependencies. The independent Pons grader in work/rc2/pons expects DIRECT_BOOK to point to the matching external book. The book is inaccessible to the static interpreter and used by assessment scripts only. No ARENA assets are needed. Older local prerequisites and compiled artefacts are outside the Git bundle.

Start with empty work/tactics, retaining all committed results. From the root run

```sh
set -eu
export PYTHONDONTWRITEBYTECODE=1
p=foundation/tactics
bash "$p/build.sh"
for step in learn freeze test_train rebuild probe grade match causal ceiling recover cost; do
    python3 "$p/$step.py" c
done
bash "$p/verify.sh"
```

The independent rebuild creates new repositories with the same pins. Reusing the original paths checks stored records. Timings and zip bytes can vary. The separate portable replay matched all 37,250 primary player decisions including the stored continuations. The exhaustive diagnostic is intentionally isolated after fitting. No records from it are inputs to acquisition or execution.
