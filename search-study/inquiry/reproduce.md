# Reproduce the inquiry

Use Bash from the repository root, with assertions enabled. We ran macOS,
Python 3.12, NumPy 2.4 and Rust. Keep the frozen prior studies and compiled
player sources available. No external models, network access or GPU are needed.
The existing Mac guard uses nice 17, one library thread and pressure checks.
Run these commands sequentially because the visit diagnostics share scratch files.

```bash
set -e
s=search-study/inquiry
mkdir -p work/inquiry
(cd "$s" && shasum -a 256 -c SHA256SUMS)
guarded() { python3 search-study/iii/guard.py "$@"; }
inquiry() { guarded python3 "$s/$1.py" "${@:2}"; }
guarded python3 search-study/address/compile_address.py base
guarded rustc --edition 2021 -C codegen-units=1 -O "$s/ask.rs" -o work/inquiry/ask
inquiry learn_questions
inquiry league run regen audit
inquiry ceiling
inquiry inspect_inquiry
inquiry scale
inquiry cross fit
inquiry cross assess
inquiry proxy_check run
inquiry repeat_proxy run
inquiry repurpose run
inquiry check_transfer
inquiry validate
inquiry cost > work/inquiry/repeat-cpu.csv
export RAYON_NUM_THREADS=1
ruff check "$s"
ruff format --check "$s"
rustfmt --edition 2021 --check "$s/ask.rs"
clippy-driver --edition 2021 --emit metadata -Dwarnings "$s/ask.rs" -o work/inquiry/check.rmeta
(cd "$s" && shasum -a 256 -c SHA256SUMS)
```

All writes to evidence paths require exact equality if the file exists.
For a quicker replay omit the run arguments to proxy_check, repeat_proxy
and repurpose to use stored visit transcripts. The league validates all
game paths and outcomes. Audit replays a complete opening for every batch,
fit, colour and arm (264 games). Regen checks starting boards. To force
all 10,560 games to run again, use a disposable checkout with no games-*.gz
in inquiry/results and skip the first checksum call. The cpu.csv sample is
machine-specific and kept separately from the rerun. Floating point and
gzip bytes may depend on toolchain versions.

## Reading the evidence

* Game files have opening ID, arm number, seat, doubled points and a hex
  move sequence including the prefix. 00 denotes A1, 3f H8, 40 pass.
  IDs start at 12000. Arm order is in queries.py.
* inspect_inquiry.sample reconstructs the order of outcomes.gz from the
  first occurrence of each oriented mover/opponent bitboard pair.
  Each assessment row contains move and signed outcome pairs. Visit files
  store move and visit pairs with four consecutive blocks of boards.
* Each config has 24 instructions of seven unsigned 16-bit words, 24
  coefficients, 32 stratum means, three margin boundaries, one flip cut,
  one acquisition limit and one override cut. Directions are in row-major
  order around an omitted centre. The wire payload excluding the four-word
  batch header takes 832 bytes per fitted family with 64-bit floats.
  JSON is the portable storage format. The parent and board scratch are extra.
* For online inspection import evidence before other studies to initialise
  the frozen study paths. After building both Rust executors the following
  code prints two candidate squares and every frozen readout's decision.
  The solver is unnecessary.

```bash
PYTHONPATH=search-study/inquiry python3 - <<'PY'
import evidence
from queries import Address, from_batch, choose, names
q = from_batch(Address(0, [(2242238488655957511, 9420587540910584)]))
print(q.moves)
print(dict(zip(names, q.moves[0,choose(q,"othello",0)[:,0].astype(int)].tolist())))
PY
```
