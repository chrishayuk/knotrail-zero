# Reproduction

## Archived evidence

Run `bash foundation/disagree/verify.sh` at the checkout root with Python 3.12 and rustc. This checks the recorded games, nomination, paired statistics, exclusion set, the 401 forced loss, tactical witnesses and actual reply trees. It runs the notebook cells and checks the offline HTML. It uses recorded optimal-action grades. Optional `python3 foundation/disagree/inspect_demo.py --browser` uses Chrome and Python Playwright. All board indices and stored columns start at zero. Displayed columns start at one.

## Cold player from a local archive

The separate untracked work/disagree/graphs.zip contains all 60 Core databases, pins, Python adapters and local macOS binaries. The recorded local SHA-256 is 74f90d20956462c46aef272bae187ca144c1a24ab744809379236674fca6e61c. Verify with `shasum -a 256 -c graphs.sha256` in that directory and extract the trusted local zip into an empty folder. From the extracted root run

```sh
chmod +x target/release/zero-gap target/release/fragment
db=work/disagree/fragment1.db
pin=$(python3 -c 'import json,sys;print(json.load(open("pins.json"))[sys.argv[1]])' "$db")
printf '5051100415114232630\n' | python3 -I portable.py "$db" "$pin"
```

Expect 4, displayed as column 5. Use runtime.py for the non-fragment databases. Cold replay matched 48,732 nominated player turns and 98,304 fragment decisions. The graph supplies the executable structure. The generic compiled interpreter supplies the operations. The certificate viewer only replays recorded outputs.

## Regenerate

Use an isolated worktree and follow [teacher prerequisites](../teachers/RUN.md), including [gap prerequisites](../gap/RUN.md). Use Core 0.10.2 and the experimental Learn 0.2.0-alpha.1 source under work/alpha-learn, clang++, Cargo with cached dependencies, Python 3.12, the six previous depth-12 graphs, original museum and pin, work/teachers/mask.lib, work/teachers/pool0.gz through pool5.gz, work/direct/deep0.txt through deep5.txt and the earlier policy libraries. The auxiliary assessment uses work/rc2/pons and DIRECT_BOOK pointing to its separate 7x6.book file. No neural opponent is needed. Live dependencies and older scratch inputs are outside the Git recovery bundle.

Retain committed receipts. Start with empty work/disagree. The training jobs reuse completed blocks. Use work/teachers/STOP to request a stop at the next supported check. Never supply the solver records to fitting.

```sh
set -eu
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
a=foundation/disagree
bash "$a/build.sh"
python3 "$a/exclude.py"
for job in acquire qualify8 position post rebuild; do python3 "$a/$job.py" c; done
python3 "$a/build_lemma.py"
clang++ -O3 -std=c++17 -shared -fPIC "$a/static.cpp" -o work/disagree/static.lib
for job in mine static_test transfer playback suffix cold; do python3 "$a/$job.py" c; done
bash "$a/verify.sh"
```

The committed panel and trace receipts are compared on rerun. Timing observations are preserved from the first run. Fresh archives may differ at the byte level. The competitive screen is gated and the confirmation generator is disabled. Do not reuse these panels for nomination of future models.
