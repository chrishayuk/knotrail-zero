# Foundation 2 · Learning to repair

[Protocol](PLAN.md) · [All paired results](TABLES.md) · [Executable notebook](Commitment.ipynb) · [G1 replay](../night/Agreement.html) · [Receipts](results/)

**Keep the six Foundation 1 incumbents.** Recognising a future problem
did not reliably identify an available repair. Giving the learner a
strategy choice even when the next moves agreed was useful for exposing
that distinction. The learned commitment mechanism failed the registered
threshold for improved play. Direct and Guided were assessed separately.

## Guided · a first competitive pilot

Two panels of 64 fresh Othello openings, 8 or 16 moves into a legal
random game, both colours against Foundation 1 Guided. Each configuration
played 256 games. All used Foundation 1 Guided until eight empties.
The frozen Guided prior is VALUE fit 0 (B). Direct's incumbent is fit 1
(A). This distinction matters when interpreting the control.

| Final eight empties | Score vs Guided, 95% interval | CPU ms per own non-pass |
|---|---:|---:|
| Reconsider the prior each decision | 50.20% [45.20, 55.19] | 2.0005 |
| Commit to the selected prior and continue search | 48.24% [42.78, 53.71] | 2.0002 |
| Always use A as prior, without investigation | 47.07% [41.70, 52.44] | 2.0002 |
| Follow the selected Direct strategy to the end | 38.09% [33.35, 42.82] | 1.7490 |

The first three arms used the same two-millisecond CPU allowance per
decision, with per-side credit. Each probe, proposal and search ran on
the charged native clock. The literal arm stopped searching, leaving some
of its allowance unused. CPU excludes process startup, game coordination
and I/O. Timings determine simulation counts and vary by run. A fixed
100-simulation parity test matched all 128 openings to the frozen binary.

The supplied probe tried two fixed and four sampled opponents on matched
tapes. Each test started with A. B needed a win paired with an A non-win.
Stop on the first witness. Reconsideration used 8,372 simulated lines,
compared with 1,961 for commitment. Commitment minus reconsideration was
−1.95 pp [−8.86, +4.96]. Commitment beat literal follow-through by
10.16 pp [3.00, 17.31]. That comparison also changes actual expenditure.
No arm beat the existing player convincingly. A witness about one Direct
policy does not certify a Guided decision, which can override the prior.

## Direct · first moves and later divergence

Six histories per target, three initial and three replication fits. Two
fresh panels of 512 six-empty roots were generated after all 42 exports
were sealed. Selections were evaluated without lookahead. A guarantee
means winning against every opposing reply when following a specified
policy, including pass handling. Exact outcomes were used for assessment
only. The fixed strategies were the same two VALUE fits as above.

* B guaranteed 57 victories unavailable to A. At 32 roots the first
  consequential split was immediate, at 21 it was one own turn later,
  and at four it was two own turns later. These are the earliest splits
  along shared prefixes with a refutable A continuation and a winning B
  continuation. Turn counts include passes. The original G1 case was
  excluded, then its two policy proof streams were reproduced exactly.
* Of 673 A failures, 440 were unwinnable and 233 were repairable with
  optimal play. The new alarms found 190.83 of the latter on average
  versus 198.53 expected under matched random selection. Their advantage
  was concentrated in already unwinnable positions on both panels.
* The repair-specific selector learned from asymmetric sampled success.
  It retained an average 29.33 of 57 B-only wins versus 28.11 expected
  at identical selection counts. It lost 22.17 incumbent guarantees.
  Neither panel established a reliable advantage. A learned prediction
  alone cannot establish the required counterexample.
* The primary matched comparison applied the **same** relative selector
  once versus at each later action. Commitment minus repeated selection
  was +0.16 pp [−0.38, +0.70] and +0.10 pp [−0.54, +0.73]. Commitment
  gained 23.17 and lost 20.50 on average across 1,024 roots. A two-turn
  commitment also failed the criterion. Strict evidence for releasing B
  yielded no rules. An exploratory ties-neutral reverse comparison acquired
  11 rules across five fits, without reliable improvement.

## What actually changed in learning

A fresh scratch build uses the Foundation 2 experimental Learn consumer
with minimum support of 16 informative changed decisions in discovery
and eight in private qualification. The 15 local observations, directional
thresholds, optional parent gates, qualification rule, default policy,
persistence scope, probes and termination logic are supplied. The graph
learns thresholds, dependencies and which side to prefer. The two outputs
are policy identities, so they remain distinct even when the underlying
actions match. The application of authority over time is experimental
Zero code. No new shared library abstraction or primitive was introduced.

On the original six disagreement populations, assigning ties to A gave
one nomination, rejected. Using the same rows and minima with zero reward
for ties gave 60 nominations and 12 admissions across five histories.
This fixed an acquisition bottleneck, but gained 39.50 and lost 33.00
guarantees on average. It scored 48.27% [45.01, 51.54] against Direct.
Positive screens alone do not establish useful strategic knowledge.

The new all-root fits used 4,608 disjoint teaching and private qualification
positions (six, four and two empties). The later exploratory competitive
check used the same openings as Guided. Neutral and strict disagreement
models were active throughout. Late programmes used A until six empties.
Root commitment scored 49.51%, renewed choice 49.41% and specific repair
48.89%. Identical fits and games across methods do not add independent
observations. See the tables for each fit. All confidence intervals are
conditional on the frozen histories. The examination is small for rare
repairs. No conclusions about human ratings or larger clocks follow.

## Connect Four · what happened before ply 36

The earlier 57 unwinnable disagreement roots were reached by random
legal generation. Pascal Pons WDL scores were reconstructed from the
empty board through every prefix. On 51 paths Red first gave up its win
on move one. On 55 paths it later regained a forced win. The median
final surrender was ply 31. A would have kept the position won on 56
of the 57 final occasions, B on 33. That is a statement about the move
under optimal follow-up. These were not mistakes played by Zero.

In panel c1, index 241, Red's final opportunity followed
`41613236767551271442` (one-based columns). The generated move was 6.
A proposed 2 and B proposed 3. Only column 4 won. The full action vector
was independently queried using the Pons all-moves mode. A chooser
restricted to A and B has no winning action at this prefix. All 57 paths,
intermediate surrenders and final action vectors are in results/origins.json.

## A falsifiable commitment rule

After the main examination, we compared three supplied rules using the
same paired continuations at every common decision. **Hold** probes once
and commits. **Reset** probes again and defaults to A each time.
**Retain** probes again and defaults to the current policy. Only switch
from the default on a witnessed non-win and an alternative win against
the paired opponent. This follow-up uses extra inference. No new rules
were fitted. See [the execution code](repair_witness.py).

At a root with an all-replies guarantee, the current policy wins every
legal sampled continuation. A non-win witness cannot occur. Every legal
reply to its chosen move therefore leaves another guaranteed continuation
for that policy, and induction applies until termination. Consequently
Retain preserves any guarantee of Hold with the same root probe, even
when the strategies share a first move. This requires faithful, frozen
policies, legal full lines, strict wins and correct policy identity through
the whole history. A predicted loss, a changed policy, a search prior or
a different objective cannot use this argument.

Across the first two panels, Hold guaranteed 398 victories, Reset 415
and Retain 417. Retain preserved all 398 and won 14 positions where neither
fixed strategy could guarantee victory. Reset also won those 14. The
reconsideration enabled those additional wins. Keeping the current
strategy instead of defaulting to A accounted for only two differences
in guaranteed outcomes, both on panel 1. This does not establish a
general competitive advantage under equal compute.

**Panel 1, root 429.** The root investigation records one A loss paired
with a B win. Both start H8. After A1 the new six pairs are all wins
for both. Reset therefore chooses A and plays H7. The legal line
H8 A1 H7 A5 H6 A8 loses. Retain keeps B and plays A5, preserving a
verified win. Identical new evidence can lead to different decisions
depending on what had already been justified. The notebook exposes
this choice. No exact values participated in the decision.

### Fresh witness holdout

After fixing all three procedures, a further 512 fresh roots yielded
159 guarantees for A, 175 for B, 189 for Hold, 203 for Reset and 203
for Retain. Retain preserved every Hold win, added 14 (2.73 pp of the
panel) and guaranteed ten victories outside the union of A and B.
The predeclared holdout criteria passed. Retain alone won board 506 and
Reset alone won board 471. The two procedures tied in aggregate.
Across all 1,536 boards the corresponding counts for A, Hold, Reset and
Retain are 510, 587, 618 and 620. Only the last panel is independent
confirmation of this follow-up. A total of 24 Retain wins lay outside
the union. Full paired probes at each own decision can be much more
expensive than a single root check. The probe records are for the checked
reply trees, which stop at the first refutation. They are not estimates
of total competitive CPU. The holdout does not qualify a search-free
learner, nor does it show a general benefit of always retaining a policy.

[Commitment evidence for Learn](LEARN.md) documents the proposed
research boundary. Next, test using evidence against the current
strategy in the metered Guided player. The present Guided pilot
restarted probes from A or held one prior. It never used the Retain
procedure with an evolving search prior. Preserve the static-prior
control and measure displaced simulations.

## How to replay

Use the Foundation worktree root. The portable checks require Python
3.12 and rustc. The notebook uses only the Python standard library.

```sh
python3 foundation/repair/verify.py
python3 foundation/repair/metrics.py | diff - foundation/repair/TABLES.md
```

The verifier checks sealed fit receipts, matched qualification accounting,
all policy outcome streams, Othello minimax answers, archived switches and
complete game terminal scores. The separate live board 36 check in
check.py requires the original players. The portable regression uses
the frozen action streams. Receipt auditing does not regenerate CPU clocks
or reconstruct every source policy call.

The original experiment uses the local Foundation scratch build from
[Foundation 2](../two/README.md), its pinned experimental Learn dependency,
the native VALUE builds, work/cup/audit, work/f2/verify-o, and the Pons
solver and book in PONS_DIR (default ../crossover). Neither the Pons
executable nor its book is redistributed. Native time monitoring uses
macOS. Run in an isolated reproduction checkout with empty work/repair2
and separate output directory. Do not overwrite the tracked receipts
with a fresh timed trial. The launcher delegates to the original single
worker pressure guard and retry policy. STOP in work/repair2 requests
a stop. Keep the frozen source and identical toolchain for replay.

```sh
mkdir -p work/repair2
python3 foundation/repair/run.py trace collect build fit reverse
python3 foundation/repair/run.py repair_exam guided competition check
python3 foundation/repair/run.py repair_witness holdout
```

Guided used a scratch copy of the Othello engine with CPU accounting.
Two Python module-name collisions interrupted initial launches before
Guided play and holdout generation. Unique module names resolved both. Existing championship
binaries, website deliverables and other projects were untouched. The
independent ARENA clocks have their own [progress snapshot](results/clock-snapshot.txt).
