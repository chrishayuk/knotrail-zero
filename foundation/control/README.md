# Foundation 2 • Should Zero trust its own continuation?

[Interactive evidence matrix](Trust.html) · [Executable notebook](Trust.ipynb) · [Controller protocol](PLAN.md) · [Reuse protocol](REUSE.md) · [Native protocol](NATIVE.md) · [Records](results/)

**Keep Foundation 1.** Reusing a continuation's own teaching games to
judge an earlier decision made it look considerably better than it did
on disjoint games. This difference propagated into actual play. Distinct
evidence reduced the frequency of corrections, with no confirmed competitive
advantage. We used two research workers supplied by Learn, changing no
production API.

## The same continuation, judged on different games

Each of six controllers learned from 48 opening pairs. For each controller
we froze everything after the first correction. We then measured the
effect of forcing that first correction, followed by the frozen continuation,
relative to stopping immediately. Include games with no proposal as zeros.
Rows are the six teaching panels. Columns are the six continuations.
Values are changes in game credit in percentage points.

| Games | A | B | C | D | E | F |
|---|---:|---:|---:|---:|---:|---:|
| A | **3.17** | −4.25 | −4.30 | −0.22 | −1.91 | −2.52 |
| B | −1.69 | **3.91** | −0.22 | −1.17 | 0.04 | −2.82 |
| C | 0.09 | 1.30 | **6.94** | 0.82 | 1.52 | 1.39 |
| D | −1.35 | −2.69 | −1.04 | **2.91** | −2.65 | −2.26 |
| E | −0.56 | −0.43 | 0.69 | −1.56 | **5.25** | −2.65 |
| F | −3.21 | −1.56 | −2.00 | −1.82 | −1.43 | **4.47** |

Every continuation scored highest on its own games. Every panel rated
its own continuation highest. The diagonal mean was +4.44 pp. The other
30 cells averaged −1.28 pp. These are dependent training estimates.

Refit **only the first decision** in all 36 combinations. Evaluate both
colours on 256 further opening pairs using the same 12 frozen source
policies. Reuse and disjoint comparisons preserve the mix of every first
panel and every continuation. Each gate has 48 teaching pairs. Disjoint
combinations see 96 unique pairs over their lifetime versus 48 for reuse.

| Measured on fresh openings | Reused games | Disjoint games |
|---|---:|---:|
| Games granting first correction | 67.37% | 26.40% |
| Whole-game score | 49.01% | 49.71% |
| Incumbent wins retained | 71.89% | 89.19% |
| New wins per 100 games | 12.63 | 4.90 |
| Previous wins lost per 100 games | 13.84 | 5.32 |
| Expected score with randomly placed grants at same rate | 49.11% | 49.67% |

The grant difference measured 41.04 and 40.90 pp on the two panels,
pooled **40.97 pp [39.99, 41.96]**. The score advantage of disjoint
training was +0.69 pp [−0.011, +1.40], below the declared evidence
threshold. On the six other source fits the grant difference was 23.34 pp
[22.45, 24.23] and score difference +0.11 pp [−0.67, +0.89].
The random comparison is a post hoc exact expectation, matching the number
of first grants among opportunities per source and controller with the same
later rules. The retention difference is consistent with intervening less.
No evidence of improved targeting follows from retention alone.

## Training with the controller's own future decisions

We used all terminal correction programmes from [Permissions](../permissions/README.md).
A is frozen Othello Direct VALUE fit 1. The proposal layer can choose A's
runner-up at 16–40 empties. The opponent always plays A. A refusal returns
control to A permanently. This constraint allows every possible stopping
point to be scored by complete legal games. At execution the controller
needs only the current offer and number of prior grants. No search or
solver supplies the decision.

At each depth, compare stopping with granting once and either returning to
A (isolated) or following the already learned later decisions (deployment).
The latter is fitted backwards from the last observed proposal. Both see
the same offers along the repeated trajectory. We also impose a one-use
limit on each frozen controller. This trains authority over existing actions.
The proposal generator, stopping semantics and backwards fitting order
were supplied by us.

| Controller | Full deployment | At most one use |
|---|---:|---:|
| Learn, isolated target | 50.04% | 50.63% |
| Learn, deployment target | 50.06% | 51.19% |
| Exact context lookup, deployment target | 49.98% | 51.14% |
| Pooled empirical benefit, deployment target | 49.59% | 51.27% |
| Unconditional | 45.87% | 51.52% |

On 256 opening pairs, the deployment target led to 80,482 actual
corrections versus 20,784 over 36,864 matched controller × source ×
seat × opening cases each. **+0.014 pp [−0.72, +0.75]** was the full
execution difference. On six other source fits it was −0.079 pp
[−0.76, +0.60]. The training-by-permission interaction was −0.55 pp
[−1.73, +0.63] on the original sources. No competitive result passed
the private screen on 64 other pairs. All policies remained available
for assessment with no reselection.

### What actually transferred from Learn?

The exact CONTEXT-001 worker receives four opaque attributes. Zero supplies
bits for empties ≤28, score gap ≤0.1, local vote, and threshold distance
≤0.25. At each use index the same fields can support opposite outcomes.
Across six teaching panels 39 of 52 groups with non-neutral evidence
contained both signs. Even separating source identities gave 185 conflicts
in 277 informative groups. These are groups of coarsened observations.
They need not represent identical boards.

Learn independently reproduced the [raw contradiction](results/development.json)
as inconsistent. To test the original exact mechanism we gave it the sign
of summed paired gains per cell, omitting ties. An artificial choice
between two arithmetic groupings encodes the decision. Learn chooses all
shortest consistent projections. Only unambiguous grants execute. Zero
supplies the arithmetic binding examples and mapping. We enumerated all 16
possible queries before assessment. Direct cell lookup and pooled gain
control for the preprocessing. The projection added +0.076 pp [−0.048,
+0.200] over direct lookup on source games. Only 61 of 80,482 grants
involved a cell with no training observations at that depth.

A deliberately selected [teaching example](results/distinction.json)
separated all seven non-neutral outcomes using threshold distance alone.
The other 22 outcomes were ties. On new panels the frozen rule classified
14/29 and 10/33 non-ties correctly, versus 19/29 and 16/33 for always
granting. There were 93 more ties. This is a small diagnostic against
trusting exact agreement on a selected sample.

## Native Learn authority on real payoffs

Learn supplied an experimental Rust worker during this campaign. We
registered a [new comparison](NATIVE.md) before its trials. Each first
offer receives paired terminal credit relative to stopping, including
ties. The worker sees only the four binary fields as predictors. It
compares the pooled rule and subsets of up to two attributes by excluding
an entire opening group (both colours, all sources together). A prediction
requires a strictly positive estimate and agreement between tied winners.
The mean over training examples gives more weight to openings generating
more offers. Assessment averages all starts, including zero-offer games.

For each fixed continuation k, the first gate learned on the next panel
cyclically, then separately on all five other panels. This prevents a
producer from learning on the evidence used to judge its output. The
consumer enforces this exclusion. The worker observes direct group IDs
only. Across different controllers the same panels are reused.

| Teaching pairs | First gate | Games granted | Score vs A | New wins | Lost wins |
|---|---|---:|---:|---:|---:|
| 48 | Native pooled | 13.25% | 49.99% | 846 | 854 |
| 48 | Native contextual | 21.72% | 49.82% | 1,344 | 1,428 |
| 48 | Original grouping adapter | 23.51% | 50.02% | 1,510 | 1,513 |
| 240 | Native pooled | 0.00% | 50.00% | 0 | 0 |
| 240 | Native contextual | 20.02% | 50.31% | 1,337 | 1,212 |

These are new 256 paired openings and 36,864 dependent source cases per
row. The primary paired difference was −0.168 pp [−0.465, +0.128],
negative on both panels. The secondary difference was +0.315 pp
[−0.523, +1.153]. The larger pooled model declined every intervention.
One unconditional correction scored 49.99%. On the same openings with
six other sources the differences were +0.081 pp [−0.117, +0.280] and
+0.024 pp [−0.816, +0.865]. Transfer is across source fits, not domains.
The controllers did learn different routing conditions. Their competitive
benefit remains unestablished.

## Interpretation and handoff

The arithmetic worker's exact consistency test and the direct payoff
worker's group-held-out estimates answer different questions. Both were
executed unchanged. Learn independently replayed Zero's small development
conflict. Zero independently reconstructed the held-out scores, selected
keys and predicted grants on all 16 inputs for 24 native fits. Keep the
supported protocol and dependencies distinct from the invocation result.
A useful common contract would include the learned producer's evidence
ancestry, origin group, permission, executable continuation, displaced
alternative, paired consequence and uncertainty. A held-out row may still
have influenced the computation being judged.

Next test whether **independent evidence at multiple depths** helps beyond
reducing the rate. Match lifetime episodes, intervention count and number
of evaluations. Use fresh populations and a control that simply samples
permissions. For language, group by story and check upstream producer
exposure before comparing incremental log scores and autonomous generations.
No language or mathematics performance was measured here.

### Scope and uncertainty

All comparisons use frozen A from the previous study, standard 8×8 games,
both colours, fresh 8/16-ply paired openings, win one, draw half. Analysis
uses means within openings over seats, source programmes and controllers,
then approximate 95% intervals with 1.96 standard errors over independent
openings. These intervals are conditional on the trained programmes. The six
teaching panels, overlapping fits and 36 combinations cannot be counted as
independent replications. The controllers share the original proposal and
policy families. Individual histories are in [exam](results/exam.json)
and [native results](results/native-results.json). No perfect-play,
rating, cross-domain intelligence or lifetime efficiency claim. The gains
and losses count games against A. A draw replacing a win counts as a lost
win. The earlier midgame permission studies remain separate examinations.

### Reproduction and verification

The offline HTML is self-contained. Run the notebook with Python 3 in this
folder or the Foundation worktree. The following checks run from the worktree
using Python 3.12, the repository's historical Python support and rustc.
They replay recorded outcomes and do not require the Learn binaries.

```sh
python3 foundation/control/verify_control.py --offline
python3 foundation/control/verify_reuse.py --offline
python3 foundation/control/rate.py
python3 foundation/control/native_exam.py --offline
python3 foundation/control/audit_native.py --offline
python3 foundation/control/view.py
```

For full regeneration use the [Permissions workspace](../permissions/README.md)
and its frozen VALUE inputs. The supervised route uses macOS, a disposable
work/control, work/night for the lock, and the pinned research binaries
supplied separately by Learn. Set LEARN_CONTEXT and LEARN_AUTHORITY to the
binaries whose SHA-256 values are checked by authority.py and paired.py.
Keep the original output records as equality checks. Inputs and requests
are deterministic. Each model is read again via a new process, then
compiled into permission decisions covering the finite four-bit vocabulary.
The ephemeral Learn databases are recreated on demand from the teaching
records. Only the receipts, sources, tables and checks are committed.

```sh
mkdir -p work/control work/night foundation/control/results
python3 foundation/control/guarded.py teach fit screen exam verify_control
python3 foundation/control/fixture.py
python3 foundation/control/distinction.py
python3 foundation/control/guarded.py reuse verify_reuse paired native_exam audit_native
python3 foundation/control/rate.py
python3 foundation/control/view.py
```

Across the three studies, 1,120 symmetry-distinct starts, 110,039 distinct
terminal histories and 792 sampled live executions were checked. The
grouping models were rebuilt from observations for 122 distinct label sets
and 31 in the crossed check. This verifies recorded predictions and receipts,
not a promise of future compatibility. The offline demo passed desktop and
mobile Chromium tests. The ten successful monitored stages used roughly
370 CPU seconds including supervision, excluding auxiliary audits, rendering,
archival and three failed imports due to legacy module-name collisions.
Those collisions were resolved before the affected evaluations. No changes
to championship players or shared projects. [Clock snapshot](results/clock.txt)
counts completed games only.
