# ADDRESS-006–014 · What would change the decision?

[Protocol](protocol.md) · [Follow-up](followup.md) · [Reproduce and run](reproduce.md) · [Earlier study](../address/README.md)

**The learner found consequential addresses. It rarely chose well enough
to improve play.** On the primary comparison, learned navigation beat
global aggregation by an estimated 0.10 percentage points, with a paired
95% interval of −2.72 to +2.93. Both were slightly below the frozen player.
Searching again offline often showed which of the top two moves was better.
A second study isolated how little of that signal the small learned
programs could carry forward.

## ADDRESS-006 · How much could a lookup change?

On the earlier ordinary late-game panels we enumerated 3,840 instructions
per family per history. For each board allow no change, or add one gated
observation with coefficient in [−0.8, 0.8] to each legal move. The
observation has at most two values on a board. Each group keeps its
original internal order. Testing the two endpoints and zero therefore
finds every attainable winning choice under deterministic first-max ties.
This gives an exact ceiling within this intervention class. Hindsight can
pick a different instruction and sign at every board.

| League panel, 953 errors across 20,313 decisions | Repaired with all 3,840 | Repaired with earlier 24 | Best fixed instruction and sign per fit, net |
|---|---:|---:|---:|
| Local conjunction | 953 | 654 | +36 |
| Global count | 946 | 773 | +60 |
| Located | 951 | 499 | +24 |
| Immediate neighbour | 953 | 581 | +31 |

On the random panel, located instructions could repair 2,494 of 2,502
errors, with 1,513 accessible using the earlier 24. Best fixed net gain
was 67 against 149 global. Even a blind neighbour offers abundant ways
to redirect a move. The difficult part is identifying when to redirect
and in which direction. The fixed column uses the best **endpoint** or
zero in hindsight. It bounds neither multirule policies nor game scores.
[Exhaustive counts](results/ceiling.csv)

## ADDRESS-007–011 · Ask about a consequential disagreement

Three archived UCT 512 histories each supply 192 games. The only training
target is the sign of the difference in visit counts between the frozen
runner-up and leader. Ties contribute zero. We omit forced moves and
positions with four or fewer empty cells. The 6077 challenge stays outside
the fits. The base player uses the stateless CONTINUITY head. Equal scores
break by move order, so compare only within this study.

* **007** groups decisions by margin quartile and three frozen score
  comparisons. Subtract the group's mean target and select tests that
  distinguish opposing preferences within this context. Require consistent
  covariance direction across two halves for positive ranking credit.
  Shortlist 192 from 3,840, then fit 24 distinct slots by damped residual
  updates. A conflict here means disagreement within these strata. It can
  occur without a collision of complete inputs.
* **008** calibrates a threshold for replacing the leader by the runner-up
  to maximise net improved visit preferences. The conflict arm uses zero.
* **009–010** calibrate a pre-read score margin and then a conditional
  override threshold on a separate set of games. Those two decisions
  share the same calibration population. Two histories opted out of
  retrieving any evidence. The prior arm removes the read terms while
  keeping the margin and head information and the original flip cut.
* **011** finds the nearest activation of a learned locator on a chosen
  ray. From there it follows another ray to another learned activation
  and tests a payload. The intervention called broken requires both
  hits and reads the payload back at the first. Blind substitutes the
  first adjacent square for a single-hop lookup. All preserve weights.

The first 128 games supply fitting data, the next 32 the override cut and
the final 32 the retrieval and trust tests. Frozen 254 predicates, same
24-slot readout budget, no tactical labels or inference search. Local
tests gate a second activation at the move. Global tests gate an
activation count across the whole board. Candidate gate and payload
indices match across families. The executor supplies the rays, nearest
match and two-hop operation. The learner picks their operands and weights.

### Fresh UCT 100 league

160 starts, both seats, three histories, 11 arms, 10,560 games. Half the
starts use 16 uniform placements. The others use six random moves then
18 UCT 30 placements. Score is wins plus half draws divided by games.
Intervals average seats and fits within each opening before applying a
normal 95% interval across openings. They condition on three histories.
All secondary comparisons are exploratory, without multiplicity correction.

| Readout | Score | Paired change vs frozen, pp | 95% interval |
|---|---:|---:|---:|
| Frozen | 66.09% | 0 | — |
| Local | 67.81% | +1.72 | −0.67 to +4.11 |
| Global | 65.57% | −0.52 | −3.31 to +2.26 |
| Conflict | 64.53% | −1.56 | −4.92 to +1.79 |
| Located flip | 65.68% | −0.42 | −2.40 to +1.57 |
| Retrieve | 65.62% | −0.47 | −1.78 to +0.84 |
| Trust | 65.99% | −0.10 | −1.90 to +1.69 |
| Chain | 66.61% | +0.52 | −1.18 to +2.23 |
| Read first hit instead | 67.76% | +1.67 | +0.29 to +3.04 |
| Prior only | 66.51% | +0.42 | −0.94 to +1.77 |
| Blind | 66.56% | +0.47 | −2.26 to +3.20 |

Located minus global was +0.62 pp on uniform and −0.42 pp on mixed
starts. Chain minus reading at the first hit was −1.15 pp [−2.48, +0.19].
No case for replacing the reference player. [Scores by history and pair](results/scores.csv)

On a batch of 5,574 boards, mean of three within-fit medians over seven
timed repeats, the frozen feature and scoring batch cost 41.19 µs per
position. Building the shared maps and candidate pairs with it cost
57.72 µs total. Incremental costs were 14.39 µs local, 14.54 global,
14.58 located, 14.61 chain and 2.70 gated trust. The gate skipped 82.2%
of second-stage reads while still paying the full map cost. These include
Python and child CPU, copying and amortised startup. They are offline
batch costs, with no claim about optimised native latency. Each readout
uses 832 bytes in packed numeric form. [Raw CPU samples](results/cpu.csv)

### What the decisions cost

From the 960 frozen-control games, take both players' positions with
two or more legal moves and at most eight empty squares. Deduplicate exact
ordered mover/opponent boards. All three fits decide on the same 5,574
boards. Positions from one game are related. These 16,722 decisions
describe a panel and cannot support independent per-move significance tests.

The frozen player missed 872 optimal moves. Its runner-up could recover
643. The remaining 229 require reaching deeper in the ranking. Located
flip changed 846 decisions, improving 48 exact outcomes, damaging 37 and
leaving 761 unchanged. Against the prior alone, reading the addresses
changed 623, improving 34 and harming 28. Local improved 57 and harmed 38.
Blind improved 84 and harmed 60. Chain versus its first-hit intervention
changed 195, improving 10 and harming 17. [Decision audit](results/late.csv)

Two individual interventions in fit 0 show why counting hits can mislead.
Only the payload destination of one instruction changes. Each case uses
four distinct frozen predicates. A1 is square zero and indices start at zero.

| Source | Lookup | Score with final read | Read at first hit | Cut | Effect of final read |
|---|---|---:|---:|---:|---|
| 12092, slot 12 | H6 → F6 → F1 | 0.13037 | −0.07732 | 0.125 | H6 loss to G2 draw |
| 12114, slot 21 | H2 → H7 → G8 | 0.28665 | 0.11628 | 0.125 | G7 win to H2 loss |

In the first example, predicate 149 gates H6. Going left finds 13 at
F6. Going up from there finds 248 at F1. Predicate 76 fires at F1,
penalising H6 enough to choose G2. These outcomes assume perfect
continuation after the choice. They do not certify subsequent play by
the learned player. [Paths, terms, weights and exact values](results/interventions.json)

## ADDRESS-012–013 · Two different transfer tests

* **Othello** used the unchanged coefficients and predicates, relative
  board phase, counts scaled to 64 cells, and a resized blank context
  buffer. On 384 fresh four-empty boards per width times three histories,
  optimal decisions for frozen → located were 977 → 979 on 6×6,
  1,011 → 1,016 on 8×8 and 1,027 → 1,027 on 10×10. All three paired
  intervals include zero. Independent 8×8 reconstruction checked every
  activation map, candidate pair, margin and vote input.
  [Width assessment](results/width.csv)
* **Connect Four** used the same procedure and executor, independent
  fits, 480 frozen Direct predicates and actual landing squares in a
  7×6 map. The base stateless scorer was previously fitted on games
  0–127. Use 80/24/24 within those games for the new readout. The last
  64 games per history remain outside both fits. Among 5,005 decisions,
  the frozen move matched a UCT 512 visit maximum 50.41% of the time,
  located 51.57%, chain 51.33% and global 52.91%. After removing boards
  already seen within the history, including reflections and repeats in
  assessment, 4,129 remain. Respective frozen, located and global rates
  were 49.58%, 50.64% and 51.88%. Global improved in all three histories.
  This measures agreement with rollouts. Competitive strength and
  correctness against a solver remain open.
  [All held-out games](results/connect.csv) · [Novel positions](results/unseen.csv)

## Where is the signal lost?

After play, repeat UCT 512 four times with independent streams on the same
late positions. Compare the leader and runner-up only. The search rows
give a diagnostic prediction made **on the test board**, using extra
computation. They cannot be credited to any Direct player.

| Method | Swaps | Improved exact outcome | Worsened | Same outcome |
|---|---:|---:|---:|---:|
| Learned located flip | 846 | 48 | 37 | 761 |
| First search | 6,131 | 630 | 41 | 5,460 |
| Sum four visit differences | 6,284 | 649 | 25 | 5,610 |
| All four strictly prefer runner-up | 5,370 | 581 | 2 | 4,787 |

For five to eight empty squares alone, unanimity helped 306 times and
hurt twice. Located flip helped 29 and hurt 20. Across both stages, of
846 learned swaps the four searches agreed with 319 and unanimously
opposed 261. [Proxy](results/proxy.csv) · [By stage](results/stages.csv)

We repeated the diagnostic on 1,024 new random games at exactly six
empty squares, one position each. Unanimity improved 216 outcomes and
worsened one across three fits. Optimal-move accuracy increased by
6.90 pp [5.61, 8.19] against frozen. Pooling all visits yielded +7.68 pp
[6.31, 9.05]. Located flip gave +0.07 pp [−0.33, +0.46]. A change from
loss to draw can improve the outcome while still missing a win, so net
improvements need not equal the gain in optimal choices.
[Independent repeat](results/repeat.csv)

## ADDRESS-014 · Can we learn that preference?

[Follow-up plan](followup.md) committed before this fit. Three independent
streams of 3,840 random six-empty positions. Each supplies four searches
of 512 simulations, with the single control reading only the first.
Disagreement is coded zero for the unanimity target and thus shrinks
predictions. All readouts were frozen at 47db31d before a further 1,024
random games. The exact assessor runs after all choices. No game, rotated
or reflected assessment board entered the new training sets.

| Training signal | Local | Global | Located |
|---|---:|---:|---:|
| Earlier mixed-phase fit | 2,723 | 2,725 | 2,719 |
| One search | 2,767 | 2,773 | 2,727 |
| Four pooled | 2,765 | 2,766 | 2,734 |
| Unanimity | 2,782 | 2,776 | 2,728 |

Frozen scored 2,713/3,072 (88.31%). **The planned unanimity versus single
contrast for located tests was +0.03 pp [−0.54, +0.61].** Unanimity-trained
local tests reached 90.56%, +2.25 pp [1.33, 3.16] vs frozen. Global
reached 90.36%, +2.05 pp [1.07, 3.03]. Located trailed global by 1.56 pp
[0.61, 2.52] with the same unanimous evidence. Local and global differ by
+0.20 pp [−0.44, +0.83]. Treat secondary rankings as exploratory.
The new distribution, example count and search treatment differ from the
earlier league. No post-league model entered that competition.
[All paired comparisons](results/generalise.csv)

## Next test

Predict the **incremental value of a read** after conditioning on the
local and global answers already available. Fit a cheap baseline on
other games. On held-out training games, ask which additional read
would reduce that baseline's decision error, how often it creates a new
one, and what it costs. Require replication on another opening family
before a whole-game trial. Use search votes for discovery and exact
outcomes only for independent diagnosis. Keep the global and blind
controls. This tests the same methodological question as selecting a
discriminating question in other domains while keeping implementations,
training data and results independent.
