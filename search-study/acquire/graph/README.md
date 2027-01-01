# Zero V, graph-native revision experiment

This is an independent consumer inside Zero using its pinned Knotrail v0.8.0 and public ordered2 and compute APIs. Nothing is changed in the dependency. The 263 input relations per legal move come from the frozen Othello front end. The repository stores the actual teaching columns and their visit counts. It does not contain a board adapter or the executable code for the generic operation set. These are explicit execution dependencies.

A tick operates on a whole column. Each atom is a separately addressed graph occurrence. One column per legal alternative is evaluated together across the batch. The score path never consumes outcomes or visits. During inference new observation columns override all sources, including empty overrides for the evidence nodes. The evidence-free version has no proposals and never receives labels.

The graph's offers node takes the current score, recorded evidence and its own vocabulary row as inputs. Its generic Rust implementation ranks columns by association with the unexplained within-board difference in log visit counts. It proposes products and exclusions among screened columns, including a rotating set and any promoted nodes. Pair polarity is determined by operand order. The host instantiates the four returned alternatives as native graph edits. It attaches a predicate with two actual uses, an integer adjustment of the prior score, and a comparison between the new and old scores. Each candidate receives its own local repository branch. No Git branch or remote operation is involved.

Private qualification favours reduced squared residual on 1,024 held-out rehearsal boards. The protected variant additionally refuses any loss of a previously matched highest-visit move there. These are private checks against the teacher. Solver correctness is unknown until later. The best qualifying candidate becomes the identical commit on main. Rejected candidates are still inspectable. If none qualifies, only the step counter advances. In promoted modes the predicate also becomes an input of the next offers operation. Flat mode retains its scoring effect but omits this dependency. The private branch index 99 in traces denotes no adoption.

The three fit histories each use 3,072 six-empty acquisition boards and 1,024 private boards from ACQUIRE. The graph learner uses only these sealed visits and flags. It starts from a fixed positive coefficient on the learned incumbent flag. No fit from the isolated feasibility diagnostic is imported. A separate digest comparison repeats the twelve promoted revisions in two processes with a cold copy of the closed database after six. Each resume reads only the repository plus the same executable. The archive includes every private proposal, the retained chain and the replay inputs. The source and observation adapter are still needed for new games.

## Decision-directed follow-up

Modes 3–5 replace the residual objective with an integer change in teacher top-choice matches. The offer operation ranks individual literals first and tries conjunctions and exclusions on a shortlist, with either sign of the adjustment. Each candidate changes the score by ±(701 + wave) on firing, enough to cross the initial margin of 700. Ties in discovery prefer larger log-visit gains and fewer changed moves. On the private slice the qualification operation measures matching a maximum directly. The host keeps the first highest strictly positive net result. Mode 3 (choices) keeps learned adjustments but excludes learned predicates from the next proposal operation. Mode 4 (reuse) includes them. Mode 5 (safe) adds the no-loss private constraint. The fixed adjustments, ranking search, promotion policy and qualification criterion are supplied. The learner chooses the predicates, their operands and signs. Equal numbers of private trials can require different amounts of screening work.

## How to inspect an archive

From the project root with the pinned release dependency built, run these commands with an unused destination. The last line learns one further wave without reading the teacher files. This modifies only the disposable copy.

```sh
mkdir -p work/acquire
bash search-study/acquire/graph/build.sh
d=$(mktemp -d)
gzip -dc search-study/acquire/results/native-0-promote.sqlite.gz > "$d/example.sqlite"
work/acquire/graph step "$d/example.sqlite" 1
```

For external scoring the input to `predict DB INPUT OUTPUT` is 263 consecutive byte columns of equal length, with one byte for each legal move. Output contains the little-endian i32 scores at every retained wave including the initial state, newest first. The `ablate DB INPUT OUTPUT NODE` command makes a private in-memory commit replacing a learned predicate with zero, recomputes all downstream dependents at the final revision, and asserts the unchanged head still computes the original output. It returns just the altered final score column. See `holdout.native_scores` for the independent interpreter and comparisons.

## Set-valued Othello experiment

Each of 4,096 games supplies two occupancy masks and the set of occupied cells that later changed colour. The primary snapshot is at 28–44 placements and the observation horizon is placement 54. Qualification can also inspect eight earlier or later snapshots of each path. Slots in the repository are ordinary ordered2 nodes. The Rust operation set supplies means of combining inputs, the order of candidate ranking, symmetric transformations, a fixed limit of eight additions and set union. The generic machinery does not inspect the complete future of a position.

| Node | Responsibility |
|---|---|
| 1, 2 | Colour planes, either columns or concatenations of stored columns |
| 3 | Refutations seen on the real trajectory, cleared for new observations |
| 4 | Empty starting prediction |
| 267 | Head of the current prediction |
| 268 | Propose pairs from the allowed sources, excluding held-out rows |
| 269 | Count private gains and veto any observed change |
| 270 | Library access mode |
| 300 onwards | Learned predicate and union with its parent |

An input code is eight times a field number plus a neighbour index. Fields 0 through 5 mean outside the board, same colour, other colour, empty, known same colour, known other colour. Indices 0 through 7 run clockwise from northwest. Every pair is applied with the eight square symmetries to both colours. Each output disc must be occupied. Only the comparison between a changed and an unchanged colour supplies supervision. A candidate scores by its additional claims. Proposals are ranked first by fewest refutations, then greatest coverage. Only the best four enter private branches. Accept a proposal if it adds private coverage with zero observed refutations on the acquisition and private examples. All other trials remain separate from the active program. The multi-snapshot variant counts added coverage on the primary private slice and gives every extra observation only veto power.

The first two graph controls can use raw fields alone or also consult the very first discovery. Every control can retain all preceding claims. The full experiment also allows the latest learned result as an addressable operand of the next proposition. The policy of union with the parent mechanically prevents discarding an old prediction. It also preserves **wrong** predictions. Consequently the meaningful tests are independent correctness, additional coverage, interventions, and which historical alternatives were available for selection.

### Inspect a concrete acquisition

The [second exam example](../results/demo.json) is game 299 (zero based) of the random distribution. It was selected retrospectively to display many additions beyond the first two waves. Columns run A through H. X and O are occupied cells. Each digit on the right gives the first wave when the revised graph predicted that the corresponding disc would never flip. A dot on the right means unclaimed, including empty cells.

```text
    ABCDEFGH      ABCDEFGH
1   XXXXXXX.      1234578.
2   XXXXOXOO      26.....8
3   XXXXXOXO      3......7
4   OOXOOXOO      5......5
5   OO.OOOOO      4......4
6   OOOOOOOO      3......3
7   OO.O.OOO      26....62
8   OOXOOOOO      12.54321
```

A1 is marked from two outside observations. B1 and A2 then appear using the previous result, followed by A3. At wave six, B2 satisfies the newly chosen pair of same-colour predictions at B1 and A3. The earlier repeating rule by itself cannot reach B2. The same new predicate reaches B7 and G7. The graph then returns to the earlier predicate at waves seven and eight. This is a finite graph of learned applications. There is no autonomous invention of a loop or proof for arbitrary positions.

To reproduce this path see [the accepted and rejected revisions](../results/review-0-chain.txt). Node 305 tried a candidate covering 87 primary private discs. Fourteen counterexamples were found by recovering earlier and later snapshots. A different candidate covering 83 passed. The counterexamples came from the same paths, with no observation of the external examination. The full prefix and independent flip witnesses are in challenge-0.gz. For an isolated intervention, facts-drop replaces a step with a pass-through of its parent and recomputes all remaining steps on a private in-memory branch. See [surgery.csv](../results/surgery.csv).

The save-and-resume control for the chained graphs closes after acquisition one, copies the repository to another path and continues in a separate process. The resumed trace and every subsequent accepted pin must exactly match the uninterrupted run. No source files from another learner are needed to execute the graph commands. At the root, set up the native executable as above and use:

```sh
d=$(mktemp -d)
gzip -dc search-study/acquire/results/review-0-chain.sqlite.gz > "$d/claims.sqlite"
work/acquire/graph facts-step "$d/claims.sqlite" 1
```

The final command explores a ninth step on the copy. It is outside the eight-step qualification. No saved published player is modified.

## Restore a previously rejected computation

Run `python3 search-study/acquire/recover.py` after compare_facts.py. It finds all cases in which the revised qualification changed one step. In a disposable copy, facts-revise reads the alternate predicate body from a branch of the **original** graph, requires the same dependencies and commits only that node on the fully learned head. No later predicate or edge is regenerated. It records the undo as another commit. A new process reopens the file and independently executes the three heads on 1,024 boards. See [original, alternative, edited and restored pins](../results/restore.csv).

| History | Edited node | Correct claims lost | Correct claims added | False claims removed | New false claims | Boards differing after undo |
|---|---|---|---|---|---|---|
| 0 | 305 | 6 | 0 | 10 | 0 | 0 |
| 2 | 307 | 1,137 | 740 | 25 | 0 | 0 |

History 1 required no change. Individual edits reproduced the entire reviewed program's predictions, including all consequences of later processing. Undo restored the original outputs exactly on the tested boards. It created a new historical revision. This is an important separation between structural locality and behavioural locality. A single replacement can change hundreds of correct conclusions.
