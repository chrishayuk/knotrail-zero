# Reproduction

From a checkout root run `bash foundation/abstract/verify.sh`. Use Python 3.12, clang++ and rustc. The archived test recompiles the static matcher and independent referees, reruns both ceilings, induces the banks from training proofs, checks candidate grants, resamples matched controls, verifies outcomes, replays the illustrations and executes notebook cells. It reads frozen grades, graph exports and decisions. Run `python3 foundation/abstract/demo.py --browser` with Playwright and Chrome for the optional offline rehearsal at 390×844 and 1440×900.

## Isolated player

The untracked local archive work/abstract/roles.zip holds the six Core databases and generic macOS executables. In work/abstract run `shasum -a 256 -c roles.sha256`. Extract the trusted archive separately. From the extracted directory run

```sh
chmod +x target/release/roles
db=work/abstract/1.db
pin=$(python3 -c 'import json,sys;print(json.load(open("pins.json"))[sys.argv[1]])' "$db")
printf '["46300100442536522",null]\n' | python3 -I direct.py "$db" "$pin"
```

On board 117 expect zero-based column 3 and a commitment beginning with 43. Input must be a legal nonterminal history. Pass the returned commitment only on the next turn of the same game and revision following the actual move and opposing reply. Reset the token at a new game.

## Live procedure

Follow [QUIET prerequisites](../quiet/RUN.md) including the historical sampling libraries, policy graph, work/alpha-learn, cached Rust crates and external assessment binary and book. Start with an empty work/abstract directory and the committed evidence intact. Set REPRESENT to the sibling LEARN-INVENT-REPRESENT-001-016/experiments/learn/repair/represent directory. This is only required for the two original Learn checks. The 13 input clauses, graph pin and source digest are archived separately. No Learn project edits are required.

```sh
set -eu
export PYTHONDONTWRITEBYTECODE=1
p=foundation/abstract
mkdir -p work/abstract work/quiet
python3 "$p/ceiling.py"
python3 "$p/import_learn.py" "$REPRESENT"
python3 "$p/induce.py"
clang++ -O3 -std=c++17 -shared -fPIC "$p/relations.cpp" -o work/abstract/roles.lib
python3 "$p/build.py"
python3 "$p/native.py" c
python3 "$p/evaluate.py" c
python3 "$p/grade.py"
python3 "$p/intervene.py" c
python3 "$p/bridge.py" c
python3 "$p/restore.py" c
bash "$p/verify.sh"
```

The external scorer caches batches in work/quiet/abstract_grades*. Use a clean scratch directory to force regrading. ZIP hashes and local timings may vary. Raw receipts in results are gzip-compressed JSON. Read with the archive module from this folder. Stored columns start at zero. The assessment, counterexamples, controls and example selection have no path into fitting. Binary archives, live dependencies and the external solver are outside the Git bundle.
