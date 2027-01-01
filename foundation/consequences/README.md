# Foundation 2 • Learning from future behaviour

[Interactive replay](Mind.html) · [Notebook](Future.ipynb) · [Registered contrasts](PLAN.md) · [All results](TABLES.md) · [Receipts](results/)

**Retain Foundation 1.** Changing how a policy will be used later changes the
evidence for choosing it now. Across fresh Othello positions, teaching with
those later decisions produced a small directional improvement. Neither
primary comparison passed. No full championship, promotion or shared API
change followed.

## One policy, two deployment conditions

A is Foundation 1 Direct (VALUE fit 1). The new search-free layer can use
the other of the two actions already ranked by A. At 16–40 empties it
observes the score gap, whether the existing local judgement changed the
ranking, distance from its threshold and local observations for both moves.
At other times A acts unchanged. No second strategy or search is used at
inference. A scratch native build exposed these inputs. Before any lessons
the first build missed the dot product helper. Including the original
helper resolved it. The first action was checked against frozen A at every
lesson and whenever a correction was considered in the games.

At each training position take either action, then play A on future turns.
Use final win/draw/loss against A, B and four matched random opponents with
the two policy comparisons weighted twice. The rules learn on gross outcome
differences, including corrections and regressions. Eight corrections were
admitted across five of six fits. Each accepted prefix played complete games
on the same paired opening panels, preserving the unchanged fit too.
The final score against A was **46.09% [44.01, 48.17]**. Against B it was
49.32%, a change of +0.88 pp [−3.04, +4.80] over A's score.

We then intervened on repeat use. Keep identical weights, opponents,
openings and first correction. Return to A after that correction in one arm.
The other may keep intervening. These are separate fresh tests.

| Population | At most one | Repeated | Difference in points, 95% interval |
|---|---:|---:|---:|
| Initial follow-up, fits 0–5 | 51.63% | 46.97% | +4.65 [1.78, 7.53] |
| Independent replication, fits 6–11 | 49.67% | 46.19% | +3.48 [−0.98, 7.94] |

Both panels in both runs favoured limiting use. The replication missed
the pooled interval requirement. Variation between fits was substantial.
History 2 gained 14.45 pp from the limit and history 5 lost 4.69 pp.
Neither sample established a win over A with the cap. The permission limit
was supplied. This intervention isolates the effect of allowing all later
uses, including changes to the positions encountered. It does not isolate
a particular harmful second move or prove the training mismatch was the
only cause. No external strength claim follows.

## Learning against the actual decision sequence

B is VALUE fit 0, stronger on the preceding six-empty examination and
again on this examination. Starting with B, three learned layers can keep
or replace the policy on successive own non-pass turns. Then the learner
holds its last choice. It can switch even when the move stays the same.
The turn schedule, policies, 15 inputs, switching operator, counters,
support floors and scoring objective were supplied.

Train the third decision first, then the second, then the first. For
each conditional pair, hold the actions, board, incoming policy, legal
opponents and random tapes fixed. In one lesson set, play the selected
source until the game ends. In the other, execute every already acquired
later rule, including any reversal. The final layer is shared because
there are no later changes. The two complete programmes use the same
execution machinery. This is backward training of a bounded sequence.
Weights and rules stay frozen during play.

At the first layer, including later changes altered sampled outcomes on
1,256 of 4,608 rows. The weighted preference reversed sign on 318. On
716 rows the margin changed while the two initial actions were equal.
These are learning data, separate from the following two fresh 512-root
examinations with all legal opposing replies checked.

| Strategy | Guaranteed victories out of 1,024, mean over fits |
|---|---:|
| A alone | 307 |
| B alone | 339 |
| B plus last learned decision only | 341.83 |
| Add the consequential middle decision | 338.50 |
| Add the consequential starting decision | 337 |
| Three decisions trained with fixed continuations | 332.33 |
| Fixed starting rule with consequential later rules | 333.17 |

The complete consequential learner gained 4.67 wins on average over fixed
lessons, +0.46 pp [−0.13, +1.04]. History differences were +4, +11, +11,
−8, +2 and +8. Both panels leaned positive. Isolating the first decision
by holding the consequential future fixed gave +0.37 pp [−0.10, +0.85].
The programme still averaged two wins below B, gained 20.33 guarantees
and lost 22.33 versus B. It secured 6.17 that neither fixed strategy
possessed and lost 3.67 where both strategies had guaranteed victory.
The later layers alone offered the best observed mean in this sequence,
but this is a diagnostic observation. No sustained cumulative improvement
or lossless coexistence was demonstrated.

### Board 102 and the harder counterexample

In the first panel, history 0, board 102, both policies begin A1. B alone
guarantees victory and A alone does not. Allowing the learned later changes
exactly reverses that ordering. With B selected initially, White can now
force a non-win along A1 H3 G1 F1 B1 pass B2, ending 27–37. With A
selected initially, the learner changes to B after H3, plays B1 and
guarantees victory against every reply. The fixed teacher's initial rule
chooses B. The consequential teacher's chooses A. The second panel
contains a parallel example on board 15, history 4.

In the first panel, history 4, board 374, both source policies guarantee
victory independently. With the later changes enabled **neither initial
choice suffices**. Even perfect selection at the first decision cannot
repair this particular future. These examples were selected after testing.
Board 194 was excluded from training and replayed separately.

Across 6,144 history-root combinations, the unique winning source
reversed on 69, spanning 39 distinct positions. In 66 the first moves
were identical. With the consequential future frozen, the consequential
starting rule chose correctly on 31 of those 69 against 36 for the fixed
starting rule. This descriptive subset directly challenges the hypothesis
that Zero has learned to anticipate interference reliably.

### Interpretation for Learn and other consumers

Distinguish a proposed answer from a commitment to the continuation that
produced it. Record the incoming state, first use, future policy pins,
permission to repeat, challenge tapes, and the scope of qualification.
Preserve both outcomes even for identical emitted moves. Learn already
handles the matched comparisons, with the existing experimental positive
search and Core revisions. Zero owns game rules, rollout policy and
deployment scope. No change to Learn, QLM, Maths or ORGANISE is needed
for this test. A future language experiment could hold the first word
fixed and score later predictive losses with one versus repeated use.

**Next controlled test.** Qualify each new correction against the entire
revised player playing from the start of a held-out game. Compare a
single-use licence, repeated deployment and a learned stop decision using
identical candidate sets. Allow retaining the incumbent. Measure effects
from the second intervention onwards and recheck decisions made earlier
when a later layer changes. A safe policy fallback is essential on cases
like board 374.

## Measurement and reproducibility

Intervals are normal approximations using positions, or paired openings
with both colours, averaged over fits before estimating uncertainty.
They are conditional on frozen histories. Variation by history is in
[TABLES.md](TABLES.md). Neither the 6,144 history-root records nor
repeated games on shared openings are independent samples. Each game
panel contains 64 distinct opening pairs per fit and opponent. Repeated
deterministic game paths can be identical. Ceiling rows allow hindsight
over two starting identities with the specified later rules, excluding
unavailable continuations. Every initial row carries both policy outcomes.
Exhaustive checks enter assessment only.

Offline reproduction uses Python 3.12 and rustc from the Foundation root.

```sh
python3 foundation/consequences/reconstruct.py
python3 foundation/consequences/score.py | diff - foundation/consequences/TABLES.md
python3 foundation/consequences/flips.py
python3 foundation/consequences/illustrate.py
```

Reconstruction checks the 23,040 distinct teaching and private qualification
rows, graph pins, accepted steps, action streams and terminal scores. It
recomputes the switching decisions from archived source observations,
independently checks the guarantees with Rust and replays complete games.
It does not recover raw VALUE scores from weights or identify opponents
by move sequences alone. Optional viewer test uses Python Playwright and
local Chromium (set CHROMIUM to an executable if needed). It exercises all
twelve settings offline at 1440×900 and 390×844. The notebook runs without
a browser. The viewer uses recorded results from the verified replays.

Full regeneration requires the [Retention workspace](../retain/README.md)
and its dependencies, including the pinned experimental Learn implementation
and Repair scratch consumer. Use a disposable Foundation checkout with the
prior inputs intact and clean output directories. Keep the historical
receipts for the offline comparisons. Intermediate caches are local.
The original adapter names the evidence source retain/ with distinct
role, history and content digests. All new repositories are isolated
under work/consequences.

```sh
mkdir -p work/consequences foundation/consequences/results
python3 foundation/consequences/run.py backward examine direct_fit matches
python3 foundation/consequences/once.py
python3 foundation/consequences/run.py replicate
```

The monitored backward fit and examination took 227.21 and 42.45 CPU
seconds respectively. The independent competitive replication took 126.96
CPU seconds. Initial Direct acquisition and game comparisons ran separately
at background priority without aggregate CPU accounting. These costs
include supervision where recorded. No matched clock claim is made.
The unrelated [ARENA snapshot](results/clock.txt) reports verified pairs
only. No clock worker was controlled by this experiment.
