# Reproducing the Othello pilot

Use the repository root on the study branch. Source snapshots and game
records are local. No account, engine changes or neural runtime are
required for Othello. Use stable Rust and Python with NumPy. The external
opponent preflight is a separate Connect Four programme.

## Verify saved evidence

```sh
s=search-study/iv
guard=search-study/iii/guard.py
(cd "$s" && shasum -a 256 -c SHA256SUMS)
python3 "$guard" python3 "$s/compare.py"
python3 "$guard" python3 "$s/persistence.py"
python3 "$guard" python3 "$s/map.py"
python3 "$guard" python3 "$s/verify.py"
```

The guard uses macOS pressure information. Run the inner Python
commands directly where the guard is unavailable. Keep BLAS threads
at one. Leave Python assertions enabled. To see the heatmap, open
[heatmap.html](heatmap.html) from the filesystem. The optional
`view_test.py` exercises the local file with Playwright and Chromium.

## Regenerate from scratch

Use a separate clean checkout for a rerun. Keep recorded study files
in place for byte comparisons. The source tree for the Championship II
tag must be present. The [prior adapter](../iii/port.py) checks all eight
module sources and the release tree. The isolated driver uses the same
move buffer, rules and self-play semantics as the original Othello pilot.
The learning function lives in [teach.rs](../../src/teach.rs). Calls are
in [study.rs](study.rs). These commands use one worker in sequence.

```sh
s=search-study/iv
guard=search-study/iii/guard.py
python3 "$guard" python3 "$s/build.py"
python3 "$guard" rustc --edition=2021 -C codegen-units=1 -O search-study/iii/othello.rs -o work/iv/rules
for seed in 671101 671102 671103 671104 671105 671106
do
    python3 "$guard" work/iv/port/play train "$seed"
done
python3 "$guard" python3 "$s/compare.py" run lock
python3 "$guard" python3 "$s/compare.py" run
python3 "$guard" python3 "$s/persistence.py" run
python3 "$guard" python3 "$s/map.py" run
python3 "$guard" python3 "$s/verify.py"
```

Existing validation and match transcripts are cached. To regenerate all
matches and persistence observations, move the copy of the results
directory to a comparison location in the separate checkout before the
first command. All original frozen Othello opponents remain in the
[preceding study](../iii/records/transfer/). The guard creates work/iii
and the builder creates work/iv. Training creates the results directory.

For each recorded match, fields are opening index, opponent, seat,
policy index, twice the score, then the complete line including the
opening in two-digit hexadecimal square indices. Square 00 is A1.
40 denotes a pass. Opponents 0–2 are historical policies in the order
given in the [protocol](protocol.md), 3 is UCT 10 and 4 is UCT 30.
A grade of 50% means half of available points, draws included. Scores
for each opening pair are compared before forming intervals. Check
the candidate lock digest in the log before inspecting confirmation.

The probe files contain game, placement count, two 64-bit occupancy
planes for mover and other, then thirteen sets of maximising squares.
The empty scorer marks every legal action. Lines beginning with path
record the complete reference game. No post-move information enters
the scorer. The standalone rules replay checks all match transcripts.
The independent mask interpreter samples the first eight probe games
per history and checks every candidate choice set on their decisions.

## External Connect Four check

Use the pinned external checkpoint in [external.py](../../neural/external.py)
and the CPU-only Accelerate export from the
[preceding native study](../iii/reproduce.md). The native preflight
needs local files work/crossover/arena.pt and work/iii/external.bin.
The prior check writes a timing record, so prepare these inputs in a
scratch checkout if they are absent. Run
`python3 search-study/iii/guard.py python3 search-study/iv/native.py`
on macOS with PyTorch and clang++. The extra print instrumentation
takes place in a copy of the earlier C++ source. This check compares
search behaviour at fixed iteration counts. It produces no timed score.

## Code checks

```sh
ruff check search-study/iv search-study/iii/port.py
ruff format --check search-study/iv search-study/iii/port.py
rustfmt --edition 2021 --config skip_children=true --check search-study/iv/*.rs
```

## Persistence follow-up

After building and recovering the original models and persistence files
as above, run these from the same repository root. They are separate
from the initial selector trial. The first named input after the guard
is always the one low-priority worker.

```sh
s=search-study/iv
guard=search-study/iii/guard.py
python3 "$guard" python3 "$s/extend.py" run
python3 "$guard" python3 "$s/chain.py" run
python3 "$guard" python3 "$s/prefix.py"
python3 "$guard" python3 "$s/channels.py" fit
shasum -a 256 -c "$s/results/channels/freeze.txt"
python3 "$guard" python3 "$s/channels.py" run
python3 "$guard" python3 "$s/channels.py" repeat run
python3 "$guard" python3 "$s/check_moves.py"
python3 "$guard" python3 "$s/challenge.py" run
python3 "$guard" python3 "$s/bounds.py"
python3 "$guard" python3 "$s/example.py"
```

For an evidence-only audit skip the fit command and drop the word
`run` from the other commands. Study CSV and JSON writers compare
existing bytes, so a mismatch stops replay. On a fresh reconstruction
use the same NumPy, CPU and compiler when comparing floating point
fits. Compare decompressed transcripts on systems with different gzip
versions. In the channels folder, files numbered 0, 1, 2 match histories
671104, 671105, 671106 in that order. A programme starts with the
coordinate bit set, then one line per clause with layer index and one
or more dy, dx, predicate triples. Predicate 0 means outside and 1 means
already marked with the same owner. Each weight row contains arm,
selected update, validation cross entropy, and 27 offsets. Match rows
give opening ID, arm, colour, twice the points and hex action path. A
pass is 40 in hex. Random discovery records use -- for a pass.

For an independent verification of the native clock rehearsal, see
[the deferred workload instructions](overnight.md). Do not start
that event as part of Othello replication.
