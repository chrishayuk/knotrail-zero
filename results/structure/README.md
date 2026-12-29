# Zero III · When does the vocabulary need to grow?

**Growth removed real contradictions. It did little for playing strength.** On three self-play histories, structural growth made both of the teacher's exact choices possible for each of 143 difficult pairs considered separately. The trained policies reproduced both choices on **zero** of those pairs. The primary student scored **22.17%** against ARENA Direct. Ordinary growth scored **22.75%** on the same games.

[Protocol before training](protocol.md) · [Frozen players](students.sha256) · [Joint capacity](bounds.csv) · [Matches](matches.csv) · [Strategy retention](strategies.csv)

## DIRECT-009 and 010 · Which conflicts matter?

We revisited the [original 480-term Direct policy](../zero-iii/README.md) and three streams of its own Guided teacher's games. A move's signature lists every active term in order. If two moves have identical signatures across two positions, reweighting preserves their relative ranking across those positions. Direct takes the leftmost move in a tie.

![Two boards that need opposite rankings of columns three and five](witness.svg)

These two boards occurred in **different** pairs. Column 3 alone saves a draw on the left. On the right it draws, while column 5 wins. Both positions are legal and both have Gold to move. Even a perfect optimiser cannot solve both using the original scores. [Check the diagram against the executable player](../../scripts/structure_witness.py)

The [detector](../../scripts/structure_pairs.py) found 107, 99 and 103 disjoint pairs within the three histories. Each teacher choice is individually expressible. Each pair requires opposite preferences, at least one strict. This matching gives a lower bound on conflicts. It does not enumerate every incompatible set. We reran feasibility against **every legal rival**, allowing one permissible target per board and one weight vector per pair.

| Permitted targets | Pairs made feasible out of 309 | Still incompatible |
|---|---:|---:|
| Single teacher choice | 0 | 309 |
| At least 80% of the leading visit count | 166 | 143 |
| At least 50% | 270 | 39 |
| Teacher or close continuation estimate | 282 | 27 |
| Best win, draw or loss under perfect continuation | 307 | 2 |

The continuation estimate considers the two most visited actions and permits an alternative within 0.10 of the teacher's four-ply estimate or better. The last row is an independent diagnostic after model freeze. The solver allows any outcome-preserving choice, including moves the teacher rarely visited. Of the 309 pairs, 216 had at least one board where every move had the same outcome. Even on the 93 pairs consequential at both ends, 91 became feasible. Both teacher choices were optimal in 205 pairs. Of those, 203 permitted compatible alternatives. The 80% rule flagged only one of the two remaining incompatible pairs. [Pair outcomes](theory.txt)

We also found a [minimal three-board conflict](cycles-301003.txt). Shared signatures require scores 3 > 1, 1 ≥ 7 and 7 > 3 using one-based column numbers. Any two boards are feasible including all rivals. The three together are impossible. The contradiction disappears under either the 80% rule or exact outcomes.

### Can one set of weights handle the entire sample?

This additional diagnostic pools all 618 occurrences across the three histories. They represent 610 distinct boards, 599 after reflection. Only 274 occurrences have moves with different outcomes. A model gets the remaining 344 right automatically. The three disjoint conflicts below each force at least one error in the original vocabulary. The third is the cross-pair conflict in the figure.

| Recorded move strings, zero-based | Best columns on first board, one-based | Best columns on second board |
|---|---:|---:|
| `602210222111100021033333` and `1211261221223333331` | 6 | 7 |
| `65021522255433333` and `536641333350225522` | 3 | 1 or 2 |
| `642013444222` and `264310444222` | 3 | 5 |

| Vocabulary | Maximum optimal decisions / 618 | Actual player / 618 | Actual on consequential decisions / 274 |
|---|---:|---:|---:|
| Original | 615 | 486 | 142 |
| Ordinary · three streams | 615, 615, 615 | 492, 490, 484 | 148, 146, 140 |
| Structural · three streams | 617, 618, 618 | 493, 489, 487 | 149, 145, 143 |

Of 132 actual errors by the parent, the minimum number that must remain is **three**. This counts unavoidable errors across the sample. It does not identify three specific decisions that must always be wrong. Structural growth eliminated even those conflicts in two streams. The remaining gap between [expressible and played decisions](expression.csv) is much larger than the demonstrated benefit of adding terms.

For this [post-freeze test](../../scripts/structure_global.py), the solver determines the acceptable sets. A temporary linear program alternates between proposing a compatible order and choosing the highest-scoring acceptable move per board. Each achieved count is checked using integer dot products with the actual tie convention. The upper bound follows from unchanged signatures on all columns in the two disjoint acceptable sets of each conflicting pair. Agreement of the bounds proves the maximum on this finite sample. No diagnostic coefficients are exported, used for training or entered into competition. This check says nothing about unseen boards.

## DIRECT-011 to 015 · Can Zero learn the missing distinctions?

The parent and teacher remain frozen. Each stream has 1,024 training games and 128 calibration games. The teacher ran 512 simulations per decision. Zero learned from the resulting 511 child visits and their reflections. The [ordinary and structural learners](../../scripts/structure_growth.py) saw the same 2,048 sampled boards per stream, including the conflict boards, and the same four pools of 1,536 candidates. We checked each pool by hash. A candidate tests observed cells at offsets from a landing square, with a reflected partner. Both arms calculate the same two scores. Ordinary growth ranks by estimated improvement to the parent's visit fit. Structural growth first covers as many unresolved opposing comparisons as possible, then uses the ordinary score. Coverage requires a nonzero change to the sum of the two preferred-minus-rival comparisons.

Each stage adds 12 pairs. The [common fit](../../examples/structure_fit.rs) takes two passes per stage with batch size 128 and rate 0.009, then averages the final weights equally with the parent, using zero for absent terms. The refit with no growth reproduced the earlier visit student byte for byte. Conflict boards receive no extra weight during fitting. Budgets match in candidate counts, scoring boards, slots and fit passes. Wall time and predicate lengths can differ.

| 80% conflicts, own histories | Pairs feasible for exact imitation | Both exact moves played | Both moves within 80% | Both moves solver-optimal |
|---|---:|---:|---:|---:|
| Refit | 0/143 | 0 | 0 | 83 |
| Ordinary | 16/143 | 0 | 0 | 84 |
| Structural | 143/143 | 0 | 0 | 84 |
| Recursive | 143/143 | 1 | 1 | 83 |
| Pruned recursive | 138/143 | 1 | 1 | 83 |

None of the vocabularies could simultaneously reproduce every exact choice in its own 82, 108 or 96 decision set. On **other histories**, excluding either root seen in the student's training paths or logged branches under transposition or reflection, structural growth made 181 of 241 pair tests feasible, versus 19 for ordinary. Both delivered zero exact pairs and 144 solver-optimal pairs. A pair can be tested against two models. [Pair-level summary](integration.csv) · [Joint tests](joint.csv)

We measured joint capacity on the previous six calibration blocks, two per history. These remove immediately contradictory pairs, so they are a diagnostic for larger sets. Each cell counts blocks in which a single linear scoring function can select every teacher move in that prefix. Each block and size may use different weights. The inherited [numerical check](../../scripts/direct-capacity.py) verifies margins or dual residuals. We reuse smaller feasible and larger infeasible prefixes by monotonicity. The first 512 are feasible with the original terms alone.

| Vocabulary | Slots | 512 | 640 | 768 | 896 | 1,024 |
|---|---:|---:|---:|---:|---:|---:|
| Original | 480 | 6 | 2 | 0 | 0 | 0 |
| Each growth variant halfway | 528 | 6 | 6 | 0 | 0 | 0 |
| Ordinary | 576 | 6 | 6 | 5 | 0 | 0 |
| Structural | 576 | 6 | 6 | 6 | 0 | 0 |
| Recursive | 576 | 6 | 6 | 2 | 0 | 0 |

Recursive construction extends earlier distinctions by one observation. Half of later candidate pools use such extensions and each later stage selects at least four. Depth reached four. Inference executes flat conjunctions. Greedy pruning removed 8, 1 and 0 reflected pairs with identical moves on 2,885, 2,647 and 2,928 calibration boards. It changed 9, 4 and 0 public decisions with unchanged accuracy counts. The second compressed model gained two fresh guarantees. Calibration agreement alone cannot certify equivalence.

## DIRECT-016 · Independent assessment

All 16 frozen players faced a fixed ARENA Direct on the same 512 fresh starts in both colours, with no search on either side. The [grid referee](../../scripts/structure_report.py) checked all 16,384 transcripts and consistent ARENA moves on 24,477 distinct prefixes. A draw is half a point. The paired interval uses the opening as its unit. The parent scored 20.90% on these starts and 73.44% on the public solver panel. The prior 23.83% used other openings.

| Stream | Ordinary vs ARENA | Structural vs ARENA | Paired difference in points, 95% interval | Structural solver accuracy |
|---|---:|---:|---:|---:|
| 301001 · primary | 22.75% | 22.17% | −0.59 [−1.51, +0.34] | 4,973/6,705 · 74.17% |
| 301002 | 22.90% | 22.46% | −0.44 [−1.36, +0.48] | 4,975/6,705 · 74.20% |
| 301003 | 21.68% | 21.78% | +0.10 [−0.52, +0.72] | 5,035/6,705 · 75.09% |

All intervals include zero. No player reached the 50% match or 90% solver targets. Streams share a pretrained parent and examination. [Full match results](matches.csv) · [Public accuracy, gains and losses](accuracy.csv)

We played 256 further starts with random, 16-rollout MCTS and Guided 512 continuations. After removing the shared opening decision, repeats within family, training positions and recorded alternatives including mirrors, the sample contains 2,208, 1,454 and 2,489 consequential decisions. Structural students got 1,708–1,733, 1,109–1,132 and 1,765–1,771 right, respectively. Ordinary growth got 1,707–1,728, 1,112–1,131 and 1,763–1,772. The families share starts and contain related positions. [Family assessment](families.csv)

For complete strategies we checked every legal defence from winning positions of at least 20 stones without immediate wins. The original cohort has 3,122 roots. The fresh cohort has 1,442 after excluding duplicates of the original under reflection. Removing 66 more roots seen in the recorded training experience leaves 1,376. We report this stricter subset below. Every failed verification includes a checked continuation to a draw or loss. Gains measure a change from the parent and can include recovery of historical strategies.

| Structural student | Original retained / 1,556 | Original gains | Fresh retained / 534 | Fresh gains | Fresh losses | Fresh total |
|---|---:|---:|---:|---:|---:|---:|
| 301001 | 1,483 | 105 | 498 | 47 | 36 | 545 |
| 301002 | 1,491 | 104 | 495 | 49 | 39 | 544 |
| 301003 | 1,498 | 113 | 498 | 44 | 36 | 542 |

The next experiment should test **which conflicts justify growth**. Use Zero's own repeated continuation outcomes to estimate whether either move is safe. Compare the same frozen vocabulary with and without joint fitting of those decisions. Keep the solver and ARENA outside both procedures.

## Reproduction

The [design](protocol.md) was committed at `9883614` and the [students](students.sha256) at `02c63e9` before external assessment. Use a separate clean checkout with the [first Direct study's dependencies and external assets](../zero-iii/methods.md). The [runner](../../scripts/structure-study.sh) rebuilds any missing self-play inputs and checks them against the original hashes. The external neural opponent runs only during assessment. The 256 reserved confirmation openings remain unused.

```sh
shasum -a 256 -c results/structure/freeze.sha256
scripts/structure-study.sh
```

Raw move strings use zero-based columns except defence suffixes in [proofs.txt](proofs.txt), which use one-based columns. Each proof row has a cohort, root and one triple per model in manifest order giving status, visits and a counterexample or dash. [Panel predictions](panel.txt) follow public, family and conflict order. Pair files give two triples of position, preferred column and rival, followed by four feasibility bits in table order before the solver row. Growth traces give stage, pair index, parent index (−1 for a new template), depth, newly covered comparisons and residual score.
