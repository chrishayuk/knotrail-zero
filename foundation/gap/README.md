# Foundation 2 Direct · Close the final gap

**The graph migration worked. The competitive challenger failed its screen.** The old player remains frozen at f3157de2. No replacement, confirmation draw, script change or release. [Protocol](PLAN.md) · [Interactive tree](Tree.html) · [Executable notebook](Gap.ipynb) · [Replay](RUN.md)

## Did Zero beat ARENA Direct?

Each test used 256 fresh six-stone openings with both seats, reused across six training histories. Neither player searched at inference. A draw earns half a point. The intervals below average histories within each opening before taking a paired t interval across openings.

| Test | Frozen 220 | Nominated blend | Paired difference in points, 95% interval |
|---|---:|---:|---:|
| Foundation 1 Direct | 59.36% | 59.38% | +0.02 [−1.09, +1.12] |
| Native ARENA Direct | 42.90% | **43.73%** | +0.83 [−0.38, +2.04] |

The blend scored 50.37% [49.39, 51.35] directly against the frozen challenger. That cleared the permissive internal point gate. Against ARENA its interval was **40.85–46.61%**. The designated build zero scored 43.36% [39.90, 46.82] against the frozen build's 40.72% on these same openings. None of the six new fits reached 50%. The 46.97% from the preceding campaign came from a different examination.

Across all six fits the blend gained 150 wins and gave up 137, counting transitions between wins and any other outcome. Draws also affect score. Treat the fits as the sampling unit instead and the difference interval becomes −0.79 to +2.45 points. Both analyses condition on aspects of this experiment. The fits share development selection and openings. [Internal results](results/hold.json) · [External results](results/screen.json)

## Is the prediction really in the graph?

The earlier version fell short. A Learn grant governed twelve blocks of serialised tree text. Individual predicates and branches were invisible to Core. The Foundation 1 fallback also needed its separate model and filter files.

In this experiment Core 0.10.2 stores executable relationships using ordered2. Each forest has an ordered sum of individually addressed trees. Each predicate has a threshold property, an observation edge and two uniquely addressed branch edges. Leaves have signed contributions in units of 0.00001. An address plus property key identifies a threshold or scalar. The choice node holds phase, participation, blending and fallback settings. The graph also holds the fallback masks, filters, four inputs of each table and 65,536 named scalar values.

The graph determines the learned prediction through a **Zero interpreter and compiler**. The runtime traverses the pinned graph, emits disposable model text in memory and compiles it for C++ evaluation. Rust evaluates the fallback from graph data. The separate raw graph walker follows actual branch edges and checks individual contributions. Core supplies storage and traversal. Zero still supplies the semantics of observations, guards and scoring. This is a domain interpreter, with no claim of generic Core VM execution.

Learn alpha.1 records acquisition of teaching evidence, grants promotion without execution, and records the new player with the actual grant among its parents. Its permission allows isolated execution only. An edit invalidates it. The experiment grants separate test permission to evaluate each edit. A stale live pin fails, while the earlier revision reproduces the original export. These checks occur on open. There is no mid-session revocation, production security boundary or statistical approval implied by the grant. Acquisition lineage explicitly marks incomplete historical coverage. Development uses temporary training files and the older loader. Frozen finalists and the migrated reference can play without them.

### One edge changes a move

After **3 1 5 5 6 4**, tree one starts at node 1617. Withdraw edge 10025374 on a private copy.

| Graph | Column 4 | Column 5 | Lead | Move |
|---|---:|---:|---:|---:|
| Original | 0.14229 | 0.09119 | 0.05110 | 4 |
| Tree withdrawn | 0.13582 | 0.08826 | 0.04756 | 5 |
| Original revision reopened | 0.14229 | 0.09119 | 0.05110 | 4 |

Column 4 still leads. Its margin falls below 0.05, so the player defers to Foundation 1. [Inspect all seven paths offline](Tree.html). The viewer replays recorded data. Separate substitution, threshold and leaf edits changed scores while leaving the chosen move alone. This is a causal control, with no assertion about which move wins.

* The migrated player and fallback each reproduced 10,883 recorded choices in isolation. The original migrated graph contains 17,802 nodes and 25,604 edges.
* The six new graphs matched direct traversal on 416 action vectors tree by tree. Compiled play reproduced the development games. Extracted graphs with just the generic runtime and binaries reproduced 113,623 nominated decisions in the internal and external tests.
* Repeating teaching and the 880-tree fit for history zero yielded byte-identical outputs. Using the existing remaining nomination inputs recreated the exact player pin. The archive audit separately checks game legality and outcomes for 53,760 games, including development controls.

## What changed in training?

Six seeds 998100–105 generated 147,456 positions at 8–19 stones. The supplied ten-ply heuristic search ran only during training. Zero learned from no opponent network or solver. At play time fixed tactical masks and spatial observations annotate legal moves. There is no game-tree recursion, rollout, simulation or position book.

Each history gave 16,384 examples to the scorer and 8,192 to a separate top-two experiment. Reflected six-ply origin groups partition the two cohorts into residues 0 and 2 modulo 4. Odd groups supply assessment, excluding known earlier six-ply roots. Transpositions, earlier ancestry and shared shorter prefixes remain possible. Development reuses 256 earlier pairs against Foundation 1. Its scores serve only to nominate a recipe.

| Development control | Mean score |
|---|---:|
| Frozen full-game scorer | 60.07% |
| 220 trees, 4,096 / 8,192 / 16,384 examples | 58.81 / 58.85 / 59.24% |
| 220 trees, original 188 observations, 16,384 examples | 58.92% |
| 440 / 880 trees, expanded observations | 59.98 / 59.29% |
| 440 plus permissive / strict relative comparison | 58.69 / 60.56% |
| Best paired ensemble, permissive comparison | 60.77% |
| Original 220 plus new 440, equally weighted | **60.86%** |

The last row won [nomination](results/choice.json). Outside the window the old player is unchanged. The larger scorers share a training sequence. The ensemble controls paired histories 0–2 with 3–5. Human choices include boosting, sampling, six-level trees, 38 additional observations per action about rival links, support and intersections, the phase window, tactical rules and thresholds. The learner fits split variables, thresholds and contributions within that vocabulary.

### The runner-up sometimes helps

On the second cohort the 440-tree scorer proposed the leading two admissible actions. A 160-tree depth-four student learned the teacher's relative value of the second from oriented differences and margin information. It used 45,816 cases after filtering extreme scores. A positive estimate or a stricter estimate above 0.04 could override the usual route.

After freezing, Pascal Pons graded win/draw/loss optimality on both seats of the designated blend's games. These are 5,282 correlated move occurrences, including repeated prefixes. Compare each decision on the identical state.

| Alternative | Reference | Changed | Corrected | Spoiled | Unchanged correctness |
|---|---|---:|---:|---:|---:|
| Blend | Frozen 220 | 479 | 61 | 44 | 374 |
| Permissive | New 440 | 515 | 57 | 64 | 394 |
| Strict | New 440 | 182 | 25 | 14 | 143 |

The extra 333 changes from relaxing the cutoff corrected 32 and spoiled 50. The strict comparison merits a future independent test. It cannot replace the frozen nominee after observing these labels. A correct action can still lead to a lost game. On the reused 6,705-position historical diagnostic the mean changed from 92.15% to 92.23%. [Diagnostics](results/errors.json)

## Cost and next test

Recorded teacher CPU was 123.66 s and student fitting 144.43 s for the new campaign, excluding predecessor training, orchestration and examinations. Build zero grew from 7,561,216 to 17,076,224 database bytes. Median warm end-to-end elapsed time rose from 89.31 to 134.71 microseconds per move across five passes of the same 5,282 positions. This includes local Python and subprocess communication. [Timing](results/time.txt) is specific to this machine.

The next useful test would freeze the strict judge separately, compare against its own parent and an equal-rate random switch on fresh openings, and measure whole-game consequences of once versus repeated use. Keep both original confirmation populations sealed.
