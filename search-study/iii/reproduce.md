# Reproduction

Run from the Zero repository root on the research branch. The experiments
are local. Nothing here updates the championship, app or website.

## Small offline entry points

* Unzip [zero-discovery.zip](zero-discovery.zip), enter its directory and
  run `shasum -a 256 -c SHA256SUMS` and `python3 replay.py`. Python 3.10+
  and a recent stable Rust compiler suffice. Tested by independent
  extraction and replay. SHA-256 of this review build is
  `8d7b9796e9fc82e4e2e4ad75fcbde298245003564140518a839be6bd0efd71a6`.
  It reproduces mask mining and subsequent distinct-cell selection from
  recorded experience, with an earlier eligibility filter as a fixed input.
  No external checkpoint, internet or championship training is needed.
* `python3 search-study/iii/witness.py` independently traverses the new
  combined strategy from its recorded position and action table.
* `python3 search-study/iii/guard.py python3 search-study/iii/audit.py`
  checks retained summaries and all recorded games with local referees.
  Requires NumPy and macOS for the scheduling wrapper. The standalone
  audit has no GPU, solver, PyTorch or network dependency. Use Python
  with assertions enabled. Replaying evidence checks arithmetic, legality
  and coverage. Proving attribution to a model requires regenerating moves.

## Unchanged Othello learner

On a Mac, the following commands serialize a low-priority reproduction.
The code compares the eight original source modules against the frozen
Championship II file tree. See [port.py](port.py), [the adapter](adapter.rs) and
[observation checks](othello.py). Use a full checkout containing the
zero-championship-v2 tag. All games below are independent of the ARENA files.

```sh
study=search-study/iii
python3 "$study/guard.py" bash "$study/othello-run.sh"
python3 "$study/guard.py" bash "$study/scale.sh"
python3 "$study/guard.py" bash "$study/probe.sh"
python3 "$study/guard.py" bash "$study/confirm.sh"
python3 "$study/guard.py" python3 "$study/cross.py" run
python3 "$study/guard.py" python3 "$study/remove.py" run
python3 "$study/guard.py" python3 "$study/matched.py"
python3 "$study/guard.py" python3 "$study/inspect_terms.py" build
for history in 421021 421022 421023 421081 421082 421083
do
    python3 "$study/guard.py" work/iii/port/play refit 1024 "$history"
done
python3 "$study/guard.py" python3 "$study/refit.py" run
python3 "$study/guard.py" python3 "$study/generalise.py" run
```

The first command also regenerates and checks the offline kit. Rust
self-play is deterministic at one thread. Forced turns are represented
in the game and skipped when converting visits to lessons. The adapter
increases the maximum move buffer and uses a dense 64-bit board. Columns,
rows, masks and generic off-board values enter the move learner exactly
as in its original code. Othello transcripts encode squares by two
hex digits in row order, with 40 for a pass. Empty policy files are
valid zero-term fits.

The refits regenerate the original lessons, compare original fits and
training traces byte for byte when present, and rerun the existing
revision function with another seed. The original comparison uses
the archived full games for the two diagonal cells. The additional
comparison generates fresh openings using Python's Random(421097).
Use `python3 search-study/iii/inspect_terms.py` without `build` to
verify the offline [decision example](term-view.html) against the
actual policy file without regenerating the probes.

Confirmation is restartable. In a checkout with saved evidence the normal
command rechecks the frozen games. To regenerate every training history,
use a scratch checkout and move its copy of the transfer records aside
before starting. The study never needs to discard the originals.

## Connect Four research

Use a scratch checkout for timed reruns. Preserve the supplied results.
Move the scratch copy of `search-study/iii/records` aside first, including
timing CSVs. Timing measurements cannot compare byte for byte. Start with
an empty work/iii. The Rust dependencies in Cargo.lock must be available
offline. This study used NumPy 2.4.2, scikit-learn 1.8.0, PyTorch on one
CPU thread for the opponent, clang++ and Accelerate for the native control.
See [the external inputs](../../neural/external.py) for pinned fingerprints
of work/crossover/arena.pt and pons.json. The separate Direct WDL audit
can run from the retained data or use the existing local Pons executable,
book and compiled Zero III Direct for a full rerun. No external weights
are part of the archive. The public solver answers never enter learning.
The administrative split generator reconstructs the existing reserve for
identity exclusions and verifies its fingerprint. No reserved games were
played, scored or used for fitting.

```sh
study=search-study/iii
python3 "$study/guard.py" bash "$study/collect.sh"
cp search-study/target/release/search-study work/iii/control
python3 "$study/guard.py" bash "$study/compose.sh"
python3 "$study/guard.py" bash "$study/spend.sh"
python3 "$study/guard.py" bash "$study/qualification.sh"
python3 "$study/guard.py" python3 "$study/library.py"
python3 "$study/guard.py" bash "$study/finish.sh"
python3 "$study/guard.py" python3 "$study/direct.py" run
```

To replay the qualifying rule on one string of zero-based columns use
`echo 6221110644441622266106000 | search-study/target/release/search-study relations proof 48,2,102`.
Replace `proof` with `act` for search-free inference and the rule with
`-` for the unaltered player. Keep all rule changes private.

For new clock matches use the same build as the control copy above.
The schedule can be stopped between colour pairs with the environment
variables CLOCK_END and NATIVE_END (UTC Unix seconds). The general
six-arm run schedules up to 32 blocks. The extra control uses independent
indices 32–47. Audit only complete common openings. The original run
used a scheduling cutoff, so an unrestricted rerun can have more pairs.
Keep the results separate. Do not restart a clock block with new
models or overwrite an earlier report with a partial run.

```sh
python3 "$study/guard.py" python3 "$study/opponent/check.py"
python3 "$study/guard.py" python3 "$study/opponent/duel.py" 25 96
python3 "$study/guard.py" python3 "$study/opponent/duel.py" 25 96 uct
python3 "$study/guard.py" python3 "$study/opponent/duel.py" 1000 24
python3 "$study/guard.py" python3 "$study/controls.py" run
python3 "$study/guard.py" python3 "$study/controls.py" run extra
python3 "$study/controls.py"
python3 "$study/score.py"
```

## Resource policy and verification

[guard.py](guard.py) sets niceness 17, limits common thread pools to one,
disables CUDA visibility and samples external process CPU, resident
memory, available disk and macOS memory pressure. It pauses its own
process group at elevated memory pressure, less than 30 GiB available,
more than 6 GiB resident, more than 1,250% other CPU or more than 600%
CPU on processes whose executable name includes qlm. Generic interpreter
processes can hide workload names. They still count toward total CPU.
The host may be busy during these measurements. At most two compute
workers ran concurrently. Waiting harnesses and players alternate.

```sh
cargo fmt --manifest-path search-study/Cargo.toml -- --check
rustfmt --edition 2021 --check --config skip_children=true search-study/iii/*.rs
ruff check search-study/iii
python3 "$study/guard.py" cargo test --locked --offline -j1 --release --manifest-path search-study/Cargo.toml -- --test-threads=1
python3 "$study/guard.py" cargo clippy --locked --offline -j1 --release --manifest-path search-study/Cargo.toml --all-targets -- -D warnings
```
