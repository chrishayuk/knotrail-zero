# Replaying JUDGEMENT

Start in the repository root, using Python 3.12 with NumPy, rustc, Clippy,
rustfmt and Ruff. Keep the existing IV, USE, CONTINUITY, PERSIST and III
files and championship tags. Use the same Mac environment for bitwise
floating point comparisons. Assertions must be enabled. The checked-in
transcripts are sufficient for a replay without generating more games.

```sh
set -e
s=search-study/judgement
(cd "$s" && shasum -a 256 -c SHA256SUMS)
mkdir -p work/judgement "$s/results"
run_study() {
    python3 search-study/iii/guard.py python3 "$s/$1.py" "${@:2}"
}
run_study assemble base
run_study experience
run_study fit_judgement
run_study rounds
run_study repeat
run_study verify_judgement
run_study verify_judgement games
run_study inspect_pair
run_study guarantees
run_study pivotal
run_study late_audit uniform
run_study late_audit competitive
run_study twins
run_study collisions
run_study views
run_study access
run_study cost
export RAYON_NUM_THREADS=1
ruff format --check "$s"
ruff check "$s"
rustfmt --edition 2021 --check "$s/evidence.rs"
clippy-driver --edition 2021 --emit metadata -Dwarnings -A clippy::manual_isolate_lowest_one work/judgement/port/main.rs -o work/judgement/check.rmeta
```

Run in Bash. The Mac guard limits threading, lowers priority and pauses for
memory pressure, external load, low disk space or competing QLM work.
The port builds in work/judgement. It reuses the previous immutable port
and generates only scratch Rust sources. In a clean separate checkout for
regeneration without transcripts, start with an empty judgement results
directory, skip the first checksum check, and add a trailing argument
`run` to experience, rounds, repeat and both late_audit commands.
Compare the checksums afterwards. Existing transcripts are never replaced.
Hardware timings are printed afresh.

The packed input record in evidence.rs holds eight little-endian doubles
followed by 254 bytes per legal move. Rows contain action count, action,
USE total, base, mark contribution, repetition contribution and two other
USE totals. Each flag is one nonzero term contribution. The Python scorer
permutes these flags with seed 679000 and builds the fixed context bank.
An executable example for a non-pass position, from the repository root,
is below. A and B are mover and opponent bitboards with A1 at bit zero.

```python
import sys
sys.path.insert(0, "search-study/judgement")
from score import Batch, names
A, B = 34628173824, 68853694464
batch = Batch(1, [(A, B)])
for name, row in zip(names, batch.predictions(1), strict=True):
    print(name, batch.moves[row == row.max()])
```

## Evidence boundaries

* Learning reads only the three experience files and previous frozen models.
  The generic pivotal follow-up is post hoc. It compares the two leading
  scores and uses every positive base pair. It sees no exact values.
* First panel seeds are 679301 and 679302. Replication adds 500. Reject
  symmetry duplicates of prior roots and matching training positions.
  Conditions share random streams by opening, seat and ply. The first six
  placements in the UCT family are uniform. The next eighteen use UCT 30.
  The other family has sixteen uniform placements. Pass is byte 64.
  Each panel line gives opening id, arm, seat, doubled score and hex moves.
  All games are replayed. The games audit regenerates 168 complete games.
* verify_judgement also compares the source engine, Python term summation,
  board readouts, four fitted rule executors, legality and exact margins.
  Collisions use legal reorderings with the same final empty cells. Input
  grouping uses exact bytes and splits even tiny floating point differences.
  The access diagnostic evaluates raw base predicates at other cells,
  regardless of occupancy. It uses no new training. The geometric view test
  aligns the actions after each transform.
* Exact labels are separate diagnostic outputs. The uniform sample takes
  the last five states up to four empties from 2,048 random sequences.
  Competitive boards come from both sides of first-panel frozen games.
  Only multi-action positions with at most eight empties enter the audit.
  Each population excludes the original post-reply position and training
  duplicates under symmetry and is internally deduplicated. Actions tied
  in this diagnostic use first index. Games use paired random tie breaking.
  Complete guarantees require winning under all ties.
