# Foundation 2 • Learning to investigate

**Learning the order of questions did not establish a stronger Othello
player.** The apparent advantage on the first openings reversed on fresh
ones. Changing which question was asked often had no effect on the chosen
move. When the move changed, the additional interventions helped and hurt.

[Protocol](PLAN.md) · [Registered recheck](RECHECK.md) ·
[Executable notebook](Second.ipynb) · [Verification](results/verified.json)

## What was acquired

We used frozen Foundation 1 Direct A, the first qualifying OBSERVE source 1
offer per seat with at least five opponent replies to each action, and
one-use permission. Keep and switch each receive a random pool of four
replies. A probe asks how both arms finish against A after a forced reply
per arm. Two probes cost four terminal lines. Keep on a tie. All later
decisions on our side follow A. No neural inference or solver.

Zero supplied four criteria. Pick the first unused reply in random order
(r). Maximise Hamming distance over A's active computations, first against
the other replies and then against the first queried reply (d). Maximise
disagreement among the next moves predicted by A, its raw base, and two
adjusted versions with and without a persistence mask (x). Try the
opponent move favoured by A in the remaining pool (f), a refutation
heuristic. Earlier positions in the random permutation break ties.
These are researcher-supplied mechanisms. The four related predictors
are not independent votes. No terminal sample certifies a forced win.

* **INVESTIGATE-001–004.** The exact uniform control averages over all
  36 pairs of two-reply subsets. For x, Learn BENCH-060 (485d9598)
  ranks the four questions by unordered pairs of predictions separated
  at equal cost. We use static disagreement and a random fallback on
  complete agreement. No row is asserted to be the true opponent.
* **005.** The Learn experimental authority worker (d213afee) trains
  pooled credit across the 16 orders relative to uniform. On the first
  64 openings in each of six histories it produced rr, tie, tie, xd, ff
  and xr. Both refusals default to rr. Two histories therefore enter
  the second stage with no learned first-stage preference.
* **006.** A new 64-opening group per history teaches the same worker
  to replace only the second criterion. Credit is the resulting change
  in terminal points vs that history's original order. It can select
  projections of up to two pre-query attributes and first-query results,
  scored by holding out opening groups. A tie or refusal retains the
  original second criterion. A pooled replacement learns on identical
  evidence. Stopping, random and hindsight controls share the first probe.
* **007.** A third disjoint group of 64 pairs teaches a zero-rollout gate
  to imitate the resulting switch using only eight supplied pre-probe
  attributes. Four of six fits selected just the pooled mean.
* **008.** The underlying components are shared. Only A served as the
  training opponent, with its first reply restricted to the complement
  of each pool for teaching. Opponent indices 0 and 2 played full games
  from fresh 8- and 16-ply starts during qualification. For each, two
  panels of 128 pairs. Both colours, same openings across methods.
  The disjoint fork restricts each opponent's first reply after intervention
  to a move outside the entire pool, then resumes its usual policy.
  A restriction can itself change opponent strength.

The six controller histories were frozen at 948741d2 before the first
examination. The independent replication changes opening groups, keeping
the same six fits and same two opponents. Prior and newly generated
starting groups were excluded under symmetry. Transpositions at later
plies and shared low-level computations remain possible.

## Complete game scores

Each column averages 1,024 games per fit including unchanged starts.
Uniform and random second use expected scores. Hindsight can inspect
terminal results and choose any remaining second probe in each arm.

| Method | Natural | Natural repeat | Disjoint | Disjoint repeat |
|---|---:|---:|---:|---:|
| A unchanged | 50.10 | 53.08 | 51.61 | 51.95 |
| Uniform replies | 50.95 | 53.95 | 51.35 | 53.08 |
| Diversity | 49.90 | 53.08 | 50.98 | 53.22 |
| Disagreement | 51.42 | 53.61 | 52.39 | 52.88 |
| Refutation heuristic | 50.98 | 54.10 | 52.25 | 53.12 |
| Stop after one pair | 51.27 | 52.74 | 52.25 | 52.00 |
| Random second pair | 51.18 | 53.39 | 51.65 | 52.61 |
| Learned fixed order | 51.84 | 53.33 | 52.42 | 52.94 |
| Pooled second criterion | 51.55 | 53.21 | 52.32 | 52.67 |
| **Adaptive second criterion** | **51.59** | **53.25** | **52.29** | **52.78** |
| Search-free imitation | 50.14 | 53.07 | 51.57 | 51.99 |
| Hindsight second pair | 60.42 | 62.82 | 61.21 | 61.91 |

Scores are percentages of points. New openings change baseline difficulty.
Compare within columns. The primary registered difference is adaptive minus
uniform with disjoint replies, in percentage points.

| Contrast | First 95% over batches | Repeat 95% over batches |
|---|---:|---:|
| Disjoint vs uniform | +0.94 [−0.05, +1.94] | −0.29 [−1.15, +0.56] |
| Natural vs A | +1.50 [−0.47, +3.46] | +0.17 [−1.79, +2.13] |
| Natural vs uniform | +0.65 [−0.35, +1.64] | −0.70 [−1.45, +0.05] |
| Natural vs fixed order | −0.24 [−0.55, +0.06] | −0.08 [−0.64, +0.48] |

Neither registered criterion passed. Paired t intervals use 32 batches
of 16 starts. Separate conditional intervals across the six fits on the
same games for the primary endpoint were [+0.20, +1.68] and [−0.75,
+0.16]. Per-opponent differences were +0.93/+0.96 then −0.04/−0.54.
Both checks are needed. All additional comparisons are diagnostic.

The analytical uniform baseline randomises **replies**. The separate
vs_rate control randomises **switches** within batches, matching their
expected number exactly. Natural advantage vs random switches fell from
+1.01 to +0.10 pp. A shared square ordering couples reply pools between
arms. Conditional on fixed membership, exact integration of a shared
random permutation instead of independent subsets changed natural scores
by −0.032 and +0.012 pp. The actual single rr realisation scored 52.25%
then 53.47%. That single seed can give a misleading comparison.

## Where the effect disappears

In ordinary replication play the second criterion changed on 2,815 of
6,048 controller-offer pairs. The actual queries changed on 2,097. Only
438 changed the move vs the frozen order. **86 improved the game result,
92 worsened it and 260 left it unchanged.** These are descriptive counts
across fits on common openings. The notebook independently replays them.

Against A's own baseline results the adaptive controller added 55.83 wins
and lost 39.50 of 499 on average in the initial natural games. It added
52.83 and lost 50.83 of 531 on replication (90.43% retained). The direct
imitator retained 99.06% but made only 28.83 switches, adding and losing
five wins each on average. These are wins against particular opponents,
not guaranteed victories. Nothing was promoted.

A stronger follow-up would explicitly estimate the value of a second
probe **conditional on its ability to change the decision**. Compare
payoff and cost with stopping, cheap random follow-up and the incumbent
on new evidence. Overlap with natural responses was 758 of 2,008 then
737 of 2,016 branch replies and zero in both disjoint tests.

## Costs and replay

* Six histories, 1,152 paired starts for teaching and 1,024 for qualification
  and replication combined. Separate Core snapshots for each fit and stage
  total 14,995,456 bytes across 24 databases. About 5.05 CPU seconds for
  measured fit-and-reopen calls, excluding game generation, observation
  extraction, data preparation and gate use.
* Two probes used four lines averaging 139.63 then 140.34 continuation
  plies after the forced replies. Stopping used half the lines. Direct
  imitation used none. The offline referee materialised all eight probe
  paths per offer plus four evaluation paths. Search budgets are matched
  in lines, not CPU. Each arm supplied four activation masks and four
  next-move predictions per reply. BENCH evaluates six possible pair
  differences per reply. The pooled gate examines one projection,
  contextual up to 67, and imitation up to 37. This is no speed benchmark.
* Original training records completed before the sandbox refused the
  timing wrapper's final system query. We verified the six outputs and
  used background scheduling for subsequent runs. An audit import was
  disambiguated before verification. Neither affected training labels.
* [Raw summary](results/natural.json) · [disjoint](results/disjoint.json)
  · [fresh](results/fresh-natural.json) · [fresh disjoint](results/fresh-disjoint.json)
  · [randomisation](results/alignment10.json). For any method read
  methods → method → score/gain/vs_random/vs_rate → batches/histories.
  Avoid population estimates from the hindsight or intermediate bookkeeping rows.

Run [Second.ipynb](Second.ipynb) using Python 3.10+ with no dependencies.
From the Foundation root use Python 3.12, NumPy and rustc for the offline
referee, score and controller receipt replay.

```sh
python3 foundation/investigate/check.py
```

The full private audit adds opening generation, native sample replay,
BENCH queries and database reopening. Set LEARN_AUTHORITY and INVEST_WORKER
to the local pinned executables. Restore work/ancestry/excluded.gz,
work/observe/native/*.rs and work/investigate/*.core.gz from the private
archive. Use `python3 foundation/investigate/check.py --full`. For a new
fit in a disposable checkout start with empty work/investigate and
foundation/investigate/results folders, retain the earlier OBSERVE data
and native inputs, then run

```sh
D=foundation/investigate
python3 "$D/games.py" train
python3 "$D/policy.py" --freeze
python3 "$D/games.py" exam
python3 "$D/measure.py" --workers
python3 "$D/recheck.py" --run
python3 "$D/check.py" --full
```

Compare actual choices and outcomes across reruns. CPU counters, revision
IDs and database hashes can vary. The private recovery script bundles this
Foundation history and championship tags and replays the results on the
same physical disk. No production Learn API, prior players or site assets
are altered by the research.
