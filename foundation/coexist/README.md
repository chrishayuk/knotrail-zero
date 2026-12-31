# Foundation 2 · Can two winning strategies coexist?

**Yes for the three held-out examples.** All three learned path selectors
won boards 63, 98 and 111 against every reply. On 6,144 new six-empty
Othello positions, two fits kept all 2,097 of A's guaranteed wins and
added 77 of the 92 available exclusively from B. Both independently
learned the same rule as the simple rollout control. A third fit lost
12 wins. No competitive player changes.

[Try the offline replay](Coexistence.html) · [Primary protocol](PROTOCOL.md) ·
[Replication plan](EXTENSION.md) · [Primary results](results/report.json) ·
[Replication](results/replication.json) · [Equal-count controls](results/budget.json)

## What the learner saw

A and B are immutable exports 8 and 10 of [Othello history 0](../two/results/o0-net.json).
A's rule for at most 12 legal moves makes it equivalent to VALUE fit 0 in
this six-empty domain. B can keep fit 1 when a parent fires and the other
proposal lies in column A. The experiment concerns these particular
revisions. Three training histories share the same parents.

Each fit used 512 fresh discovery roots and 256 separate qualification
roots. Labels compare the results of following A and B to termination
against VALUE fits 1 and 0 and four paired random opponents. The two
deterministic opponents each get weight two. The search-free local gate
sees the first disagreement along a sampled line, when present, with
new continuations from there. It can decide again at later disagreements.
The path selectors commit at the root, even when both first moves agree.
Their two action IDs denote branches, not board coordinates. Each of
nine graph fits made ten private proposals using the [Foundation 2
consumer](../two/README.md). The original acquisition and qualification
code, experimental Learn nomination and public Learn qualification were
unchanged. Reopening the graph and regenerating all fits reproduced
[the frozen exports and revision records](results/frozen.json) exactly.

The cheap path selector sees the existing 15 local observations. The
primary selector receives eight additional paired random continuations,
with streams derived from the root board and separate from training
labels. For each path it sees the sum of outcome signs, minimum, maximum
and total disc margin, and draw count. It also sees the difference in
outcome sums, total, minimum and maximum paired margin change, and number
of changed margins. Researchers supplied the policies, rollout procedure,
features, thresholds and composition machinery. Learning selected the
applicable rules. Using 16 simulated continuations is **search-assisted**.
All branches keep their original computations and fitted weights.

Exact certification is assessment only. A win requires the chosen policy
to beat every legal reply, including forced passes. A single draw refutes
it. The three examples and their complete descendant trees were excluded
from new training starts and labelled decisions under board symmetries.
The original 128 exam roots were also withheld. All trial positions are
random-play starts with six empties, no earlier pass and at least two
legal moves. There is no new full-game or cross-game qualification.

## Five approaches

Net changes in guaranteed wins against A, averaged across the three
fits per panel. Intervals are 95% paired percentile intervals from 20,000
resamples of boards, keeping fits paired within each board. They describe
board uncertainty conditional on these fits. The three histories are
not thousands of independent learning runs.

| Approach | First 2,048 | Second 2,048 | Fits winning all examples |
|---|---:|---:|---:|
| Strict preservation | 0 | 0 | 0/3 |
| Bounded losses | 0 | 0 | 0/3 |
| Unconditional B | −13 [−31, 5] | −12 [−27, 4] | 0/3 |
| Local contextual authority | −1 [−11.3, 9.7] | −7.7 [−15.7, 0.3] | 2/3 |
| Whole path, local observations | −2.3 [−11, 6.3] | −3 [−11.3, 5.3] | 0/3 |
| Whole path, learned with probes | +27 [17.7, 37] | +19.7 [11, 29] | 3/3 |
| Simple strict rollout comparison | +27 [17, 38] | +22 [13, 32] | 3/3 identical |

Strict and bounded gates observed 19, 17 and 18 damaged qualification
rows, with net scores −4, +8 and −13. Both gates kept A throughout.
The local contextual fits did find isolated wins outside the A/B union.
Their net performance did not establish improvement.

| Frozen choice | First gains / losses | Second | Fresh replication |
|---|---:|---:|---:|
| A guaranteed wins | 746 | 681 | 670 |
| B alone versus A | 35 / 48 | 26 / 38 | 31 / 35 |
| Fit 1 or 2, simple comparison | 27 / 0 | 22 / 0 | 28 / 0 |
| Fit 3 | 28 / 1 | 22 / 7 | 28 / 4 |
| Fit 3 with a supplied veto | — | — | 26 / 0 |

Fit 3 lost 7/681 wins (1.028%) in panel two. The registered 1% limit
applied separately to every fit and panel. **The primary learned method
missed qualification.** Fits 1 and 2 switch only for a strictly better
sum of win/draw/loss scores. Fit 3 switches for a score gain above one
or a minimum paired margin change greater than −6. Panel one, board
1970 illustrates the danger. Both policies won all eight samples. B's
margin increased in every pair. A nevertheless forces a win and B can
be refuted. The follow-up veto blocks a change whenever A wins every
sample. This prevented four losses but sacrificed two gains in fit 3.

## Why preservation is possible here

For any fixed policy that wins against every legal continuation, every
sampled outcome is +1. With n samples its score is n. No equally sampled
challenger can exceed n. Strict improvement with incumbent-first ties
therefore preserves every such win. By induction this holds for any
number of appended paths with fixed scores, fixed order and unchanged
policies. Alternatively, require a witnessed non-win by the incumbent
before admitting any switch. This is a one-sided safety argument.
Eight sample wins never certify a forced win. The proof relies on
executing the path that was evaluated. It gives no protection to disc
margin, draw preservation, whole-game win rate, edited descendants or a
gate that switches again partway through a line.

## Cumulative routing

The follow-up panel contained 2,048 fresh roots. Append previously
learned programs in the registered order. Cache scores, break ties in
favour of the current path and verify the identity of every earlier win.

| Path appended | Guaranteed wins | New | Lost | Union ceiling |
|---|---:|---:|---:|---:|
| A | 670 | — | — | 670 |
| B | 698 | 28 | 0 | 701 |
| History 0, export 1 | 698 | 0 | 0 | 701 |
| History 1, export 2 | 720 | 22 | 0 | 725 |
| History 1, export 9 | 721 | 1 | 0 | 726 |
| History 2, export 1 | 721 | 0 | 0 | 726 |
| VALUE fit 1 | 764 | 43 | 0 | 776 |
| VALUE fit 0 | 764 | 0 | 0 | 776 |

Three structurally separate entries behaved identically to A. Their
scores and proof streams matched exactly. At 1, 2, 4, 8, 16 and 32 probes
per path the final totals were 707, 724, 743, 764, 768 and 774. The eight
probe setting costs 64 simulated continuations per root with all eight
entries. Four additions improved the observed set. This is accumulation
by routing over frozen policies. Sustained acquisition of new policies
and improved lifetime efficiency remain open.

An exploratory equal-count comparison gave the two VALUE policies 32
probes each. Keeping fit 0 first gave 761 wins, against 764 with the
library. The library gained 12 and lost nine, paired net +3 [−6, 12].
Reversing source order gave 763 wins, net +1 [−8, 10]. All 12 extra wins
were beyond either source's individual guarantees. At 40 continuations
per root removing the three duplicates retained 764 wins, versus 758
or 762 for the two sources. No reliable net advantage over spending
the same number of probes on just the two sources is established.
Equal simulation counts do not imply equal CPU expenditure.

## Acquisition priorities

All 32 discovery blocks remain in each record, including blocks without
a positive nomination. Full history samples nominations without
replacement. Recent uses the last 16 blocks, newest first. Both fill empty
places from the same random order as the empty control. All examine 16
distinct thresholds on the same discovery rows. Net gains averaged over
fits were +0.3 and +2.7 for empty, +21.7 and +16.3 for full, +11 and +14.7
for recent, +27.3 and +19.7 for exhaustive. Recent missed board 63 in
every fit. No reliable preference for recency follows. These hints reused
discovery evidence within a lesson. They do not reproduce Learn's separate
benchmark. Creating them cost 7,024 / 7,084 / 7,248 candidate scans of
16 rows each. An exhaustive downstream scan used 1,704 / 1,690 / 1,676
thresholds on 512 rows each, versus 16 per bounded shortlist.

## Reproduction

Run from the worktree root with Python 3.12, NumPy 2.4.2 and Rust.
The lightweight audit needs no fitted binaries. It checks 36,879 policy
trees with independent Rust game rules, including the refutations,
recomputes the panel statistics and checks the archived paths. Branch
choices reuse the underlying policy proofs. Full regeneration below
also re-queries both native players to check attribution.

```sh
(cd foundation/coexist && shasum -a 256 -c SHA256SUMS)
python3 foundation/coexist/audit.py
python3 foundation/coexist/confirm.py
python3 foundation/coexist/budget.py
```

For full regeneration prepare the native Othello players and the
pinned scratch Learn consumer as in [the previous experiment](../two/README.md).
Use a spare low-priority worker and one BLAS thread. Keep the order below.
Existing compressed receipts must match on the reference Python build.

```sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
for stage in teach fit exam audit replicate confirm budget demo; do
  nice -n 17 python3 "foundation/coexist/$stage.py" || exit 1
done
```

Recorded user plus system CPU seconds on this machine were 15.07 for
evidence, 4.64 for fitting, 34.42 for the primary exam, 23.67 for its
independent audit, 50.50 for the replication and 1.10 for confirmation.
These are per-stage process measurements including setup and verification,
with cached native calls. Peak reported resident size across those stages
was 311,099,392 bytes. Timing does not establish a compute advantage.
