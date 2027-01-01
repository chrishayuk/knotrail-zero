# Zero IV · Learning which Othello discs stay put

The strongest evidence for repeating a learned computation comes from
switching repetition off **after** fitting. On a fresh panel, that one
change lowered the search-free score against UCT 30 from **58.68% to
56.84%**. The difference was positive in all three histories. On this
board a fixed number of steps would also have worked.

[Open the generation heatmap](heatmap.html) · [Inspect a counterexample](counterexample.svg) · [Replay the evidence](reproduce.md) · [Review the deferred clock event](overnight.md)

## What the learner received

The [first study](protocol.md) kept the original learner and the
Othello adapter frozen. The [follow-up](next.md) tested separate
additions to those frozen scores. Both studies used rollout self-play.
The move learner received neither strategic features nor an endgame
verifier. The separate observer received a question we chose — which
occupied cells never change owner in the remaining observations?
The observer could test coordinates, neighbouring offsets, equality,
emptiness, outside-board status and links to an earlier prediction.
We provided conjunction, repeated application and stopping options.
Zero selected the sites, offsets, conditions and a repetition schedule.

### How a rule acquired a boundary

Three random-play histories of 2,048 games used one observation after
32 turns per eligible game, with at least 16 turns still to play. We
counted any ownership reversal even if later reversed again. Sites
needed 100 exposures without a change. A new clause needed support
in 50 games without a change. The greedy covering procedure favoured
additional coverage. It makes no promise of minimum programme size.

1. All three histories selected A1, H1, A8 and H8. On the first
   [fresh panel](results/persistence.csv) these gave 1,466 observations
   without a change. Linking to same-colour neighbours supplied 790
   additional observations, also unchanged. Removing the link vocabulary
   left no qualifying follow-on clause.
2. [Blindly applying the same links again](results/extension.csv)
   failed. On development stream 672005, 206 of 1,006 additional
   predictions changed, across 202 games. In the [recorded game](results/counterexample.json)
   H8 supported H7. H6 and G7 both touched H7 and had the same
   colour. On turn 45 Black played G8 and flipped G7.
3. We reapplied the original one- and two-test miner to the remaining
   observations. Each of the 7, 7 and 8 [second-layer clauses](results/layers.json)
   paired a same-owner link with an offset outside the board. For
   example, one clause requires the left neighbour to be marked with
   the same owner and the upper-left offset to be outside. This
   restricts propagation along the boundary. The three lists differ.

![Observed reversal on the actual game path](counterexample.svg)

### Does repetition help?

After the first links, the programme could stop, apply the second
layer once, twice or three times, or run until no new occupied sites
were marked. We chose greatest coverage with no changes on development,
preferring the cheaper finite cap on ties. All selected convergence.
Every round adds sites monotonically. An eight by eight board bounds
the number of productive rounds by 64.

The [independent test](results/recursion.csv) used 2,047 eligible games
from 2,048 generated on stream 672006. Each row sees the same games.
Counts include the occupied starting sites.

| Fit | Through first links | One extra pass | Three extra | Convergence | Changes |
|---|---:|---:|---:|---:|---:|
| 672001 | 2,402 | 2,939 | 3,332 | 3,410 | 0 |
| 672002 | 2,402 | 2,945 | 3,335 | 3,409 | 0 |
| 672003 | 2,402 | 3,007 | 3,439 | 3,520 | 0 |

Blind convergence marked 8,028, of which **3,436 changed**. A
[trace from the third fit](results/trace.json) on game index 320
shows how the computation extends its reach. A1 and H1 were owned
by opposite colours. A1 supported B1, then the second rule added C1,
D1, E1, F1 and G1 on successive rounds. The off-board test prevented
turning into the interior.

**Does this establish a need for an unbounded loop?** No. A later
[fixed-depth control](results/bounds.csv) tried all 6,561 ternary
strings on each of four edges with the rest blank for each programme.
Four extra passes missed cases. Five matched convergence throughout.
The geometry check below also restricts the learned links to edges.
The supplied menu omitted fixed caps four and five. This establishes
useful repeated application, leaving discovery of the loop operator
and transfer to longer chains open.

### Which predictions are guaranteed?

We dealt with the possibility of a rare refutation in two ways.
Both checks were separate from learning and move selection.

* [All legal continuations](results/trees.csv) from 128 distinct
  four-empty roots from stream 672007 visited 4,654 nodes, 442 pass
  nodes and 1,428 terminal paths. We let either player try every
  action. Every learned clause was exposed in the [individual attacks](results/attacks.csv).
  All four blindly reused link directions had counterexamples.
  Blind convergence failed on 114 roots with 1,177 refuted claims.
  The three learned programmes made 2,016, 1,972 and 2,120 claims
  without a single refutation. Later passes beyond the first two
  supplied 760, 717 and 816 of these. Across the roots 5,001 of
  7,680 occupied discs were [permanent](results/permanent.csv).
  Even the broadest programme identified only **42.4%** of them.
* [The general proof](challenge.py) uses the supplied 8×8 flip
  rules. For a disc to change for the first time it must be strictly
  inside a straight segment. One endpoint must be vacant and the other
  owned by the mover. Every interior disc flips. No such segment
  contains a corner in its interior. Suppose all already marked
  occupied discs are permanent. If every candidate segment through
  a newly marked disc includes a marked disc of its own colour, the
  segment is impossible. That supporting disc cannot serve as either
  endpoint, and an interior supporting disc would also have to flip.
  The [enumeration](results/geometry.csv) checks every applicable
  coordinate of every clause against every such segment. It starts
  the first links from the four sites only. It then overestimates
  possible later sources by ignoring occupancy and closing over
  geometry. No segment escapes for any learned clause. Induction
  therefore establishes permanence for occupied discs marked in
  this order on any ordinary 8×8 board. The proof does not certify
  arbitrary reuse of first links or establish that every permanent
  disc is marked. The learner never received this proof.

### Does reuse save evidence?

The initial [doubling schedule](results/evidence.csv) showed all
three fits recovering all four first-link clauses by 1,024 eligible
games, with or without transferred sites. At 512 the transferred
versions recovered two or three clauses. The [exploratory refinement](results/prefix.csv)
scanned every 32 eligible games from 512 through 1,024. Each transferred
set came from a different 2,048-game history.

| Fit | First exact from scratch | With transferred sites | Fewer new games |
|---|---:|---:|---:|
| 672001 | 768 | 640 | 128 |
| 672002 | 640 | 576 | 64 |
| 672003 | 608 | 544 | 64 |

These are first sampled prefixes, conditional on our exposure thresholds.
They measure marginal evidence once the sites exist. The savings
exclude their original discovery cost. With the first links transferred,
only one fit acquired any second-layer clause by 1,024 games. The next
level still needed substantial additional evidence.

## Do these computations help play?

Three frozen default players at generation four received separately
trained adjustments. We fitted 27 additive weights per arm, for three
occupancies at nine offsets from a candidate, using the same 48 rollout
games per history plus 16 validation games at UCT 512. Fitting minimised
visit cross entropy with up to 32 full-batch updates, step size 2,
including step zero in validation. Each player used only current board
information. The site mask could flag empty learned coordinates.
Extensions required occupied discs. The plain control saw all locations.
The arms matched added weight slots and teacher games. They differed
in active inputs, stored rules and CPU cost. The plain player had
no access to the random-game discovery histories.

We froze [the fitted weights and programmes](results/channels/freeze.txt)
before scoring. Both panels use paired colours, equal weighting of
the three histories, half a point for draws, 16 random opening moves,
and UCT 30. Starts exclude recorded training and prior panel roots
under all square symmetries. The [first panel](results/channels/scores.csv)
had 128 pairs per player. The [follow-up](results/channels/repeat-scores.csv)
used 512 further pairs per player without refitting or reselection.
The last arm runs the convergence weights with only one second-layer
pass. No Zero player used search.

| Player | Initial | Repeat | Repeat history scores |
|---|---:|---:|---|
| Original unchanged | 49.28% | 47.17% | 61.33 / 33.11 / 47.07 |
| Plain occupancy | 56.18% | 54.85% | 57.76 / 50.83 / 55.96 |
| Discovered sites | 54.56% | 53.29% | 64.99 / 41.31 / 53.56 |
| First links | 53.91% | 54.96% | 64.40 / 46.00 / 54.49 |
| One second-layer pass, fitted | 55.40% | 57.32% | 66.06 / 48.83 / 57.08 |
| Repeat to convergence | **57.94%** | **58.68%** | 67.09 / 50.39 / 58.54 |
| Same weights, stop early | — | 56.84% | 66.16 / 47.80 / 56.54 |

The initial primary contrast against unchanged play was **+8.66 pp**
(95% interval +4.40 to +12.91). The advantage over plain occupancy
was uncertain at +1.76 (−3.14 to +6.65). The second panel made this
last comparison primary and found **+3.82 pp** (+1.51 to +6.14).
One history scored slightly lower than plain occupancy. The fixed-weight
removal cost **1.84 pp** (+0.53 to +3.15). Against a separately fitted
one-pass model the difference was +1.35 (−0.11 to +2.81).

Intervals use paired opening differences averaged across histories
before estimating the standard error. They describe fresh openings
conditional on these three programmes. Secondary contrasts have no
multiplicity adjustment. This replication does not establish how
often independently trained future players will benefit.

## Which revision should survive?

The [selection experiment](results/summary.csv) used six different
384-game streams at UCT 1,024, three for fitting and three locked for
evaluation. Three candidate revisions grew from each default parent
at each step. Only the first became the next parent. The alternatives
share a history. We did not feed selected alternatives back into training.
The evaluator scored all 13 available policies on each history.
It used 24 validation opening pairs against each of four opponents,
then 128 independent test pairs against UCT 30. The ridge predictor
had access to validation results, generation, term counts and teacher
divergence. Its [choices](results/lock.csv) were fixed before test scoring.

| Round | Training games | Default | Learned choice | Diverse validation |
|---|---:|---:|---:|---:|
| 1 | 80 | 26.89% | 32.75% | 32.75% |
| 2 | 160 | 40.95% | 54.88% | 54.88% |
| 3 | 240 | 47.01% | 50.72% | 50.72% |
| 4 | 320 | 48.96% | 48.96% | 51.95% |

The primary generation-four effect was **0.00 pp** (−3.57 to +3.57).
The [individual choices](results/choices.csv) gained 8.98 points in
one history, tied one and lost 8.98 in the third. All of the advantage
of diverse validation came from one history. Choosing by teacher loss
alone scored 45.96%. Optimistic retrospective selection scored 52.80%
within the final family and 58.27% across the whole history. Two of
the three historical maxima came from round two. Reviewing earlier
candidates is worth testing prospectively.

[The interactive heatmap](heatmap.html) uses the same 29,795 decisions
from 512 uniform games at every round, splitting tied maxima. Each cell
measures selection when legal minus the uniform chance on those exact
boards. The weakest final default on the test panel chose a corner
on 99.50% of [offers with a corner](results/preference.csv). That one
observable preference is insufficient to judge a player.

[![Interactive preference replay](preview.png)](heatmap.html)

## Reproduction and next test

The [protocol](protocol.md) and [follow-up](next.md) describe separate
trials. The follow-up explicitly permits experimental additions after
the frozen selector trial. See [commands](reproduce.md), [history check](history.md)
and [native rehearsal](overnight.md). Rust 1.98.0, Python 3.12.2 and
NumPy 2.4.2 were used. The ledger covers 34,944 selection games and
26,112 adjustment games. The independent grid replay checked every
match and replayed 36,192 probe decisions plus 6,887 adjusted-player
decisions with a second policy interpreter.

The next test should freeze these comparisons on wholly new policy
and observation histories before adding features. Then test whether
more general learned predicates can cover the 2,881 permanent endgame
discs missed by the broadest programme, including the interior. Retain
the blind, truncated and ordinary occupancy controls.
