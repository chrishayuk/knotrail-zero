# Foundation 2 · first shared acquisition trial

**No challenger qualified.** The rule requiring zero measured damage
declined all 49 proposals. An exploratory comparison using the earlier
positive-net rule admitted seven of 56. One composed rule acquired a
forced win outside both source policies' winning sets. It also gave up two
previously guaranteed wins. The results do not show cumulative improvement.

[Registration and addendum](PROTOCOL.md) · [Programme targets](TARGETS.md) ·
[Run the intervention](Intervention.ipynb) · [Recorded evidence](results/)

## What migrated

The isolated consumer uses published knotrail-learn 0.1.0 for matched
qualification and reopening, Core 0.10.2 for revision storage, and
the Learn agent's **experimental** PositiveSearch for eligibility filtering,
previously tried IDs, lazy scoring and stable positive selection.
The latter is a separate, unpublished research dependency. No released
Learn API currently owns the entire cycle. The original Zero producer
supplies the spatial observations, thresholds, composition, gains, graph
edits and permission decisions. The scratch build applies explicit source
substitutions to reuse that producer without changing a frozen build.
Production migration remains incomplete.

With the original criterion, both ten-proposal Foundation 1 histories
matched exactly, including pins, rejection records, parents, restored
predictions, qualification and resumed learning. The same selector ran in
both games. Retrying failed IDs after evidence changes remains open. The
trial keeps evidence immutable and does not test shared language selection.

## Results

The learner acquired new conditional switches over two frozen policies.
Connect Four offered Direct and Championship I Direct. Othello offered
VALUE fits 1 and 0. Fifteen supplied observations covered progression,
available choices, last action, coordinates and local occupancy.
No online search, exact labels or exam results informed acquisition.
The three histories per game share an external panel. They are separate
fits rather than independent copies of the test population.

| Positive-net history | Admitted | Wins retained out of original | New / lost at finish | vs Direct | vs UCT 100 | Additional opponent |
|---|---:|---:|---:|---:|---:|---:|
| Connect Four incumbent | — | 113/113 | — | 50.00% | 75.78% | 33.98% |
| C0 | 0/9 | 113/113 | 0 / 0 | 50.00% | 75.78% | 33.98% |
| C1 | 0/7 | 113/113 | 0 / 0 | 50.00% | 75.78% | 33.98% |
| C2 | 1/10 | 113/113 | 0 / 0 | 48.05% | 75.78% | 30.86% |
| Othello incumbent | — | 44/44 | — | 50.00% | 78.13% | 59.38% |
| O0 | 3/10 | 39/44 | 8 / 5 | 49.22% | 71.48% | 53.52% |
| O1 | 2/10 | 40/44 | 7 / 4 | 54.69% | 71.48% | 54.30% |
| O2 | 1/10 | 39/44 | 9 / 5 | 53.52% | 75.78% | 56.64% |

Additional opponents were native ARENA Direct and Othello UCT 300.
Each score uses 64 two-colour pairs. The unchanged controls were rerun
on these starts. All final paired intervals for differences against those
controls include zero. The [Connect Four](results/c-assessment.json) and
[Othello](results/o-assessment.json) records include the intervals, scores
by start, continuation measures and identities at every step. Counts include
replayed identical policies. On Pons the only changed Connect Four player
corrected 64 choices and spoiled 76, moving from 5,973 to 5,961 of 6,705.
The three assessed Direct targets were missed. No new search model was
tested. The four Guided and Champion targets remain open.

Guarantees are conditional on the fixed policy, every legal opponent
reply and these 128 six-empty boards per game. Connect Four late positions
were sampled by avoiding terminal prefixes, a substantial selection bias.
The second Othello history added one guarantee without loss on its last
accepted step, after losing four earlier. Switching unconditionally to
fit 0 already acquired nine and lost five. Extra wins in aggregate give
little evidence for improved judgement here.

## Board 63 · zero-based IDs

O0 proposal 8 consumes proposal 0. When the latter favours fit 0 and the
alternative lies in column A, the child keeps the incumbent instead.
On the recorded continuation H3 B2 C5 F8 the child chooses B5 over A5.
The final policy forces a win on the starting board. Both original
policies can be refuted. Withdrawing the child in a copy of the repository
restores the previous decisions on all three changed boards. Re-enabling
it restores the final program exactly. See [actual traces](results/intervention.json).
This example was selected after assessment. Its column condition has no
established general strategic significance.

## Reproduce

Run from the Foundation worktree root. The small independent audit uses
only Rust and Python's standard library. The notebook replays and edits
the archived votes. A full fit also requires the local Learn experiment
commit, the Stage 1 setup, NumPy and CPU PyTorch.

```sh
(cd foundation/two && shasum -a 256 -c SHA256SUMS)
python3 foundation/two/audit.py
```

For a clean rerun use a fresh checkout with the [cup setup](../cup/REPRODUCE.md)
complete and set KNOTRAIL_REPO to a local clone containing Learn experiment
commit 6705d557b9f06ea9d7a4602024e6bd8ee8321173. build.py only reads the
identified file and verifies its digest. It also accepts that exact lib.rs
file as its argument. No changes to the supplying project are required.

```sh
run_f2() { python3 search-study/iii/guard.py python3 "foundation/two/$1.py" "${@:2}"; }
run_f2 build "$KNOTRAIL_REPO"
run_f2 world
run_f2 train
run_f2 assess
run_f2 proof
for f in foundation/two/results/*; do cmp "$f" "work/f2/${f##*/}" || exit 1; done
```

Do not run additional training alongside two active championship shards.
The audit replays 6,144 game assignments and 1,408 policy–position trees
from the retained action streams using independent Rust rules. Re-query
the native policies with the full reproduction to verify attribution.
The results exclude third-party models, binaries and transient graph stores.
