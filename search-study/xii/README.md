# Zero XII · Computational authority

**One fixed weight cannot preserve two specific winning Othello decisions.** This is an exact result for a frozen scoring model. A useful distinction exists between activating a term and allowing it to change a move. The learned rules tested here did not reliably recover that distinction on fresh data.

[Try the two positions](Authority.html) · [Run the notebook](Authority.ipynb) · [Registered protocol](protocol.md) · [Replication plan](retest.md) · [Reproduction and schema](REPRODUCE.md)

## The counterexample

We held the H11 pre-lesson 8 scorer fixed. Let α in [0,1] scale the first update to (7, 24). This input pair counts diagonal empty neighbours where another step goes off the board. The original supplied symmetry operator counts each matching diagonal twice. We varied only the authority of this contributor. Scores below are integer millionths.

| Root | Leading scores as α varies | Exact winning range for the selected move |
|---|---|---|
| 257 | F7 = 84,172 − 18,976α. E6 = 65,871. | E6 requires α ≥ 18,301 / 18,976 ≈ 96.443% |
| 6805 | D2 = 429,930 − 18,976α. F2 = 428,442. | D2 requires α ≤ 1,488 / 18,976 ≈ 7.841% |

Ties favour the earlier legal move. Other moves cannot lead anywhere in the interval. F7 on 257 and F2 on 6805 lose even with perfect subsequent play. The intervals are disjoint. The shared half setting loses both. This proof covers uniform scalar adjustment to this one term. Other changes to the scorer remain possible.

None of the four pooled rules preserved both. The two historical regressions were 5087 and 6805. On 5087 every legal first move is winning with perfect continuation, yet the full player fails later. All four learned rules still lost both historical guarantees. The two-board demonstration pairs a genuine gain with a genuine regression.

## Is this a broader limitation?

The separate challenge sets each contain 256 six-empty roots selected for a disagreement between off and full. We independently solved all legal first moves and swept the upper envelope of their affine scores. Every line intersection and tie is evaluated with rational arithmetic on the recorded endpoints. The fixed and per-position maxima below use hindsight on these same examples. They cannot be used as deployable selectors.

| Optimal first moves out of 256 | Othello | Connect Four |
|---|---:|---:|
| Off | 197 | 182 |
| Full | 226 | 134 |
| Best single α in hindsight | 227 | 186 |
| Per-position α in hindsight | **235** | **213** |
| Binary | 221 | 182 |
| Continuous | 216 | 179 |
| Competing contributions | 212 | 181 |
| Independent consequences | 223 | 181 |

The extra opportunity was eight and 27 decisions respectively. Choosing between just the two endpoint moves in hindsight attained the per-position ceiling on these sets. On 21 and 43 positions respectively **no scalar could make an optimal move lead**. These are disagreement samples, not prevalence estimates for ordinary play.

Exact endpoint preferences differed on 51 Othello and 117 Connect Four roots. Grouping by placement count, legal count and number of affected candidates leaves at least 11 and 36 unavoidable binary errors. Adding the two leaders' score and activation summaries separates every conflicting case here, even after rounding to seven decimal places. Every informative feature vector then occurs just once. That is empirical distinguishability with no repeated examples to demonstrate a reusable distinction. The study gives no affirmative evidence that new spatial addresses are required. The generalisation problem remains.

## Prospective tests

Three separate training streams per game supplied 768 disagreements each. A shared tree-fitting procedure used paired outcomes of autonomous continuations. The primary consequence model used separate uniform random continuations. No exact outcomes entered fitting. All fits were locked before qualification. Trees act on candidate scores, including a variant that observes how two groups of frozen computations contribute to each leader. The games share the learning procedure. They have separate frozen base players and learned rules.

Each cell gives **new guaranteed wins / lost guaranteed wins** and direct game score. The first panel has 4,096 ordinary roots and 1,024 paired starts per game. The fixed-player retest has 8,192 new roots and 2,048 paired starts. The opponent always has the disputed term off, even in Connect Four where the historical joint player had it on. Each root is a fixed-policy test against every legal defence, distinct from perfect first-move accuracy. No external opponents were used.

| Othello | First | Retest |
|---|---:|---:|
| Initial guarantees | 1,258 | 2,588 |
| Full authority | +9 / −3 · 57.20% | +20 / −3 · 55.98% |
| Quarter | +1 / −1 · 52.73% | +5 / −0 · 51.78% |
| Half | +4 / −3 · 53.56% | +11 / −1 · 52.80% |
| Three quarters | +7 / −3 · 55.35% | +14 / −3 · 54.59% |
| Learned binary | +8 / −3 · 54.86% | +18 / −2 · 52.82% |
| Learned continuous | +5 / −3 · 53.30% | +13 / −1 · 52.94% |
| Competing contributions | +8 / −3 · 56.71% | +16 / −2 · 55.18% |
| Independent consequences | +7 / −3 · 56.01% | +20 / −3 · 55.19% |

| Connect Four · term 176 | First | Retest |
|---|---:|---:|
| Initial guarantees | 1,786 | 3,572 |
| Full authority | +63 / −151 · 48.44% | +170 / −306 · 50.68% |
| Quarter | +16 / −37 · 51.10% | +46 / −82 · 51.21% |
| Half | +26 / −71 · 51.00% | +86 / −153 · 52.05% |
| Three quarters | +40 / −120 · 50.27% | +125 / −229 · 52.05% |
| Learned binary | +0 / −0 · 49.95% | +0 / −0 · 50.00% |
| Learned continuous | +24 / −61 · 51.51% | +75 / −128 · 51.86% |
| Competing contributions | +0 / −2 · 49.93% | +3 / −1 · 50.31% |
| Independent consequences | +9 / −7 · 50.05% | +10 / −11 · 50.10% |

### Strict preservation and controlled interference

We required a positive net gain and a paired 95% score interval wholly above 50%. Strict allows zero lost original guarantees. Controlled allows losses up to 0.5% of the incumbent's guarantees. This is an observed budget. It gives no mathematical promise for a new population. A stronger learned result additionally requires fewer losses than full and a lower paired bound above zero versus half.

* No main rule achieved strict success twice. Othello quarter passed on the retest alone. At 0.1% no Othello arm passed twice. At 0.5% and 1% full, half, three quarters and all four learned rules passed twice. No Connect Four arm passed either panel at any of the four thresholds.
* Othello consequence scored 56.01% [54.19, 57.83] and 55.19% [53.94, 56.43], exceeding half by 2.44 points [0.42, 4.46] and 2.39 [1.04, 3.74]. It retained **exactly the same three regressions as full in each panel**. Competing contributions met the stronger criterion only on the retest. No learned advantage under the full registered criteria replicated.
* Connect Four consequence scored 50.05% [49.66, 50.44] and 50.10% [49.85, 50.35]. It rescued 144 of 151 losses on the first panel while sacrificing 55 of 63 gains. On the retest it rescued 295 of 306 but sacrificed 160 of 170. The original ROUTE tree still recovered all 21 targeted historical differences. The new consequence learner preserved only three on that historical subset. The old tree had access to those examples.
* A retrospective controller allowed to choose off or full anew on every turn could guarantee every win in their union. It could additionally combine the two into 0 and 1 further wins on the Othello panels, 5 and 4 on Connect Four. This is a diagnostic game-tree bound, with neither search nor oracle labels transferred to the learned players.

### Transfer and uncertainty

On the other 11 Othello incumbents the fixed H11 consequence controller with the same coefficient met the controlled criterion in 10, as did three quarters. The consequence score averaged 53.09% [52.42, 53.76], 0.71 points below full [−1.28, −0.14]. Relative to full, the average reduction was one lost guarantee per history [0.33, 1.67]. None met the stronger criterion for this controller. The roots are shared and the upstream scorers have three common families. This measures execution transfer of an imposed rule and coefficient, not independent rediscovery.

History 8 already contained three updates to (7, 24). Off in that case withdraws only the new increment. Excluding history 8 leaves both consequence and three quarters meeting the controlled criterion on 9 of 10 histories.

Training variation matters. The three individual Othello consequence fits scored 50.45%, 55.30% and 55.05% on replication. Individual Connect Four consequence fits lost 14, 10 and 96 prior guarantees. The pooled results are not three independent replications. See [Othello](results/o-summary.json), [Connect Four](results/c-summary.json), [replication](results/replication/) and [transfer](results/transfer.json) for each contrast. Scores, raw losses and the intervals are descriptive and conditional on these players.

## Recommendation

Preserve the current production players. Treat the computation, its activation, and its entitlement to alter the selected action as distinct. Record its signed margin contribution, displaced action, evidence source, execution and discovery permissions, and affected capability IDs. Preserve enough evidence to roll back the controller independently.

The next experiment should test **which evidence predicts the consequence of changing the leader**. Route the same disagreements to competing continuation policies and include a decline option. Compare against globally attenuated and rate-matched suppression controls. Test changes during complete continuations separately from wrong first actions. Do not tune against these examples. The present experiment proves the need for context on one pair of decisions and quantifies additional room for a controller. It does not establish how to learn one reliably.
