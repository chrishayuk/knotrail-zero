# How much did learned guidance add?

**The one-second pilot cannot distinguish Championship II from plain
rollout search.** It is reasonable to describe a victory by the frozen
implementation in the much larger historical championship. The evidence
does not identify learning as its decisive cause.

## The six-way comparison

Every entry is a score **against the same external ARENA Guided
opponent**, with draws worth half a point. Each opening was played in
both colours. Equal simulations count search iterations, including
terminal revisits. CPU times use one thread per side with excess charged
to the next turn. ARENA runs the published checkpoint through the
project's Python/PyTorch search. The time comparison permits different
numbers of simulations. All rows use the same starts within a column.

| Zero-side arm | 16 simulations | 100 simulations | 25 ms | 1,000 ms |
|---|---:|---:|---:|---:|
| Conventional UCT, random rollouts | 2.21% | 14.71% | 50.74% | 55.88% |
| Uniform prior, neutral nonterminal leaves | 5.88% | 12.13% | 31.25% | 45.59% |
| Policy only | 30.51% | 29.78% | 49.26% | 60.29% |
| Evaluation only | 28.31% | 24.63% | 44.49% | 54.41% |
| Championship I | 31.25% | 31.99% | 48.16% | 55.88% |
| Championship II | 31.62% | 32.35% | 46.32% | 63.24% |
| Pairs per arm | 68 | 68 | 68 | 17 |

The six-way comparison reached 17 complete blocks by the scheduling
cutoff. That is 2,652 games. The preset targets were 96 and 24 pairs.
Each block used four shorter-budget pairs and one long-budget pair.
Only complete common pairs count. [Games and measurements](records/controls/scores.csv)
· [Paired comparisons](records/controls/paired.csv)

At 100 equal simulations, II gained **17.65 points** over UCT
[9.49, 25.80] and 20.22 over the neutral ordered tree [12.66, 27.78].
Policy alone gained 17.65 and evaluation alone 12.50 over neutral.
The full model remains far behind ARENA in this comparison. Mean move
time was 778 µs with II, 69 µs with UCT, and about 52 ms with ARENA.
At 25 ms the difference between II and UCT was −4.41 [−14.26, +5.43].
II ran a median 8,560 iterations, UCT 22,524. Even the neutral tree
could run 28,088, yet scored only 31.25%. The work done in an iteration
matters.

The 2×2 mechanism control varies learned priors and eligibility together
as one factor, and nonterminal evaluation as the other. Removal of both
still leaves terminal rewards. A separate UCT control also changes the
search method, including rollout policy. The policy factor includes the
original interior priors. Comparing I with II tests the update at the
root. At 100 simulations II gained 0.37 points over I [−4.71, +5.45].
At one second the difference was +7.35 [−5.78, +20.48]. Neither isolates
a reliable gain from the new root policy. Clock contrasts include the
cost of each implementation.

## The one-second question

| Panel | Paired starts | II | UCT | II less UCT, pp (95% interval) |
|---|---:|---:|---:|---:|
| Primary | 17 | 63.24% | 55.88% | +7.35 [−11.33, +26.03] |
| Independent extra block | 16 | 53.13% | 54.69% | −1.56 [−16.71, +13.59] |
| Combined exploratory | 33 | 58.33% | 55.30% | +3.03 [−8.99, +15.05] |

The extension used new indices 32–47, specified before reading the
six-way scores. Across the 33 openings, II scored better on eight,
worse on five and identically on twenty. Two-sided exact sign p = 0.581.
Plain UCT's 55.30% has an interval of 44.48–66.13%. Neither a plain-search
victory nor equivalence between search methods is established. The
combined result for II is 48.88–67.79%. Keep the [original 1,024 games](../../results/championship2/README.md)
separate. The new pilot answers a different question.
[Combined](records/controls/combined.csv) · [Contrasts](records/controls/contrasts.csv)

## Native ARENA runtime

The external control uses the same checkpoint, CPU inference through
Apple Accelerate, folded batch normalisation and a C++ search. No weights
are linked into Zero. Across 6,705 positions the maximum absolute logit
difference was 0.000609, the maximum value difference was 0.000076 and
all Direct actions agreed. Search choices agreed on 96/96 single-root
cases at 16 and 96/96 at 100. At 100 the measured mean cost of search
fell from 47.09 ms to 9.62 ms. This validates the sampled decisions.
Floating point differences and deeper tree divergence are still possible.

| Zero Guided vs native ARENA | Games | W / D / L | Zero points | Median simulations, Zero / ARENA |
|---|---:|---:|---:|---:|
| 25 ms | 192 | 85 / 7 / 100 | 46.09% [40.41, 51.78] | 5,155 / 163 |
| 1 second | 48 | 23 / 6 / 19 | 54.17% [44.53, 63.80] | 850,361 / 27,762 |

At one second the common 17 pairs gave 52.94% against native and
63.24% against Python. Four pairs worsened, none improved, thirteen tied.
The two-sided exact sign p is 0.125. This thin sample makes the normal
interval unreliable. The runs took place at different times under
competing workload. The comparison concerns the complete runtime
including search. It cannot isolate the neural kernel or project to
a GPU. [Parity](records/native/check.json) · [Clock audit](records/controls/runtime.csv)

In the exploratory native follow-up, plain UCT at 25 ms scored
**44.79%** (82 wins, 8 draws and 102 losses) on the same 96 paired
starts as II. The difference in favour of II was +1.30 points
[−6.72, +9.33]. Of 96 paired results, 24 favoured II, 26 favoured
UCT and 46 tied. The native experiment has no one-second UCT arm.
It cannot settle how much learned guidance added at that budget.

Intervals use the standard error over colour-paired opening scores and
a normal multiplier of 1.96. They are descriptive, unadjusted for
multiple contrasts and may exceed natural bounds. The exact sign tests
exclude equal pairs and address direction among non-ties. The ranking
of secondary arms is exploratory. Do not pick a new champion from it.
