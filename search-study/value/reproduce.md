# Reproduce VALUE-001–008

Run from repository root with Bash on macOS, assertions enabled. Keep
the earlier research trees intact. These runs used the installed Rust
compiler, Python 3.12 and NumPy. No network, GPU, ARENA, new engine
checkout or reserved opening file is required.

```bash
set -e
s=search-study/value
mkdir -p work/value work/inquiry
(cd "$s" && shasum -a 256 -c SHA256SUMS)
guarded() { python3 search-study/iii/guard.py "$@"; }
study() { guarded python3 "$s/$1.py" "${@:2}"; }
guarded python3 search-study/address/compile_address.py base
guarded rustc --edition 2021 -O -C codegen-units=1 search-study/inquiry/ask.rs -o work/inquiry/ask
study acquisition mixed six cross
study play_value run regen audit
study examine six cross
study allocation
study verify_value
study replicate
study cpu_value > work/value/repeat-cpu.csv
export RAYON_NUM_THREADS=1
ruff format --check "$s"
ruff check "$s"
(cd "$s" && shasum -a 256 -c SHA256SUMS)
```

Every existing saved artifact must match byte for byte on the same
toolchain. The machine-specific CPU sample stays separate from reruns.
The league resumes by completed forty-opening block and fit. It checks
every recorded trajectory and score and with audit regenerates the first
paired opening in each block for every arm and fit. For complete replay,
use a disposable checkout with games-*.gz absent in value/results and
skip the first checksum command. The six-empty and Connect Four inputs
are prior archives. The exact evaluator is called in the examination
scripts only after producing the choices.

## Evidence

* results/mixed-*.json, six-*.json and cross-*.json contain stand-alone
  readouts on top of the unchanged proposal and maps.
* The league rows in games-*.gz encode opening ID, policy ID, seat,
  doubled score and full hex path. IDs 16000–16159 use starts.txt.
  IDs 16160–16199 start from the initial board. Move 00 is A1, 3f is
  H8 and 40 is pass. A draw scores half a point.
* trace.gz contains stream, history, path row, leader, runner-up, their
  outcomes and best outcome, the two risk scores, predicted incremental
  value, selected pack and a bit string of swaps in judge.names order.
  The signs in values.gz describe win, draw and loss with both players
  optimal after the nominated move. confirm.txt and confirm-values.gz
  cover a separate post-analysis replication.
* swap counts in six.csv always refer to exchanges against the original
  proposal. Improved and harmed compare exact outcome categories against
  the named comparator. Optimality changes use the best available
  outcome, so loss to draw on a winning board can help without repairing
  the optimal choice. The partial-budget rows order whole panels.
* effects.csv compares bundles to the cheap decision. The selected
  column counts assignments of the four primitive families only.
  quartile.csv orders by predicted incremental return within history.
* Every paired interval first averages by opening or board over the
  three fits, then uses 1.96 times the sample standard error. For
  Connect Four, intervals in cross.csv use per-game means within each
  history. Pooled raw rates weight decisions equally.

## Try the frozen player

The following demonstration uses a saved input and the online evaluator.
There is no call to the outcome assessor.

```bash
PYTHONPATH=search-study/value python3 - <<'PY'
from ledger import out
from judge import model, action, stage
from queries import Address, from_batch
from games import replay
from rounds import state
import json
example = json.loads((out / 'examples.json').read_text())['repair']
b,s = replay(8, [-1 if m == 64 else m for m in bytes.fromhex(example['path'])])
k = example['history']
q = from_batch(Address(k, [state(b,s)]))
cfg = model('six',k)
print(q.moves, stage(q,cfg)[3])
for arm in ('proposal','local','route','decline','compiled'):
    print(arm, q.moves[0,int(action(q,cfg,arm)[0])])
PY
```
