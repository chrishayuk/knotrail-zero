# Reproduce the Foundation championship

Run from the repository root. Use assertions in Python. Stage 1 used an Apple
M3 Max, Python 3.12.2, rustc 1.98.0 and Apple clang 21. Each game had a
low-priority single-worker process group. The two groups could run concurrently.
The resource guard suspends under high load, low space or memory pressure.
No GPU, training, network play or updates to release assets are required.

## Check the archived games independently

A standard Python 3.12 and Rust installation suffice. The first Cargo build
needs the pinned dependencies or a populated cache. Review uses the actual
Learn qualification function from the Foundation checkout. No opponent
downloads, clock replay or private website package needed.

```sh
mkdir -p work/cup
cargo build --locked -j1 --example foundation
rustc --edition=2021 -O foundation/cup/audit.rs -o work/cup/audit
(cd foundation/cup && shasum -a 256 -c SHA256SUMS)
python3 foundation/cup/review.py
```

The reviewer checks opening identities and colours, action legality, endings,
scores, pass and simulation accounting, both solvers on every six-empty
continuation, native parity counts, paired Learn deltas, standings and
uncertainty. A legal replay cannot prove that a particular engine chose a
move. The fresh-run checks below test model attribution separately.
The Pascal Pons summary requires the external cases to re-score the moves.
The historical actions remain in results/championship2.

## Run matches from scratch

Use a separate checkout, Python with NumPy and CPU PyTorch, macOS process
clocks, Accelerate and the inputs in the [external study](../../search-study/twin/reproduce.md).
Put the Pons and ARENA files verified by neural/external.py in work/crossover.
For Othello, unpack the listed Edax 4.6, evaluation and AlphaZero General
archives in work/twin and build Edax using search-study/twin/edax.sh **once**
on freshly extracted sources. Keep third-party binaries and weights out of
Git. The Edax build is single task with the opening book disabled. Both
neural models use the studied CPU implementations. Othello evaluates one
board at a time. The setup script stages a scratch ARENA parity run and
compares the converted weight digest against the existing manifest.

```sh
run_cup() { python3 search-study/iii/guard.py "$@"; }
run_cup bash foundation/cup/setup.sh
run_cup python3 foundation/cup/c.py
run_cup python3 foundation/cup/o.py
run_cup python3 foundation/cup/exam.py
run_cup python3 foundation/cup/recheck.py
```

Each game resumes by complete colour pair in work/cup/raw. Partial pairs
are recomputed. Use one writer per game, unchanged binaries and the same
machine. The header binds the rules of the event, schedule, script hashes
and starts. For a new run use fresh scratch storage. Expect CPU readings,
clock outcomes and some Edax decisions to vary. Fixed model decisions are
checked against the uninstrumented executables. To examine fresh results
without replacing the official records, run the following in the new checkout.

```sh
run_cup python3 foundation/cup/review.py seal work/cup/replication
```

## Record format

The two gzip JSONL files begin with the ordered roots, source digest and
events in schedule order. Each event consumes its stated number of lines.
Each line holds two games in entrant-first and entrant-second order.
A game contains the full action path including the opening, signed result
from the entrant's seat and one [simulations, process microseconds] entry
per **post-opening** action. Columns are zero-based for Connect Four.
Othello uses hexadecimal bytes, A1 is 00 and pass is 40. A forced pass has
zero charge. Null denotes unavailable telemetry. Clock debt and surplus
are carried by seat, reinitialised every game. Parsing and IPC are outside
the clock. Each side completes its last simulation and reports actual CPU.
Score is 100 times (wins + draws / 2) / games. Intervals use the sample
standard deviation over two-colour opening means. The contrasts table uses
the paired differences in percentage points. Gross gain and loss in its
Learn columns count signed outcome units summed within pairs, not newly
guaranteed victories. The opponent_sims field is the explicit rival search
budget for UCT and ARENA. Zero means no explicit rival budget override.
Internal and historical search players always use 100 outside clock play.
The Othello exam lists path, actions in Direct/Guided/Champion order and
the full move-to-WDL map, with values from the current mover's perspective.

Run `python3 foundation/cup/card.py` to render the offline scorecard from the
three checked CSVs. The optional `python3 foundation/cup/card_check.py`
uses Playwright and installed Chrome. Run `python3 foundation/check_books.py`
to execute the notebook cells after the Foundation example build. The card
clips the display of normal limits to [0, 100]. The CSV keeps the raw
limits for audit. Treat estimates close to the boundaries as descriptive.

The historical Othello opponents are deterministic first-maximum replays of
the public 671104/1-1 policy and 671104/4-1 policy with chain 0 and row 5
of channels/0.weights. The Othello exam uses random legal actions with forced
passes and excludes the 1,024 earlier twin exam boards under symmetry. Its
seeds use a distinct ply range from the game openings. In the games a forced
pass is recorded without asking an engine to choose. Both fixed UCT ladders
use seeded rollout search. For the frozen-player attribution check, rerun
each incumbent decision from the first and last pair of each fixed event in
the original Foundation executable. This includes pass responses.

The SHA-256 of the locally built Edax executable was
`1298aa0212a7bb086321eb4ba8a53a3e7c017844caa7750832b04d58274ac465`.
Compiler-dependent binary identity may differ on another host. See
[the external hashes](../../search-study/twin/inputs.sha256) for source,
evaluation, network and native ARENA input identities. The reviewed actions
and measurements do not include third-party executable or checkpoint files.
