# Othello · Can a saved graph continue learning?

**Yes, for a bounded prediction task.** Starting with stored Othello trajectories, a Knotrail graph discovered which discs might keep their colour. It used its previous answers as operands in further discoveries. After a change to private qualification, all three histories produced the same eight-step program. Its 314,801 claims survived every legal continuation on 17,408 additional sampled boards. That covers 45.82% of the permanent discs in the test.

**The move learner made a smaller gain.** After teaching stopped, a separate search-free learner improved six-empty decisions by 0.236 percentage points on fresh positions. No tested revision improved whole-game play. The new persistence graph was evaluated as an observer and never inserted into a championship player.

[Inspect the acquired program and a concrete board](graph/README.md) · [Protocol and follow-ups](protocol.md) · [Reproduce](reproduce.md) · [Othello championship pilot](../twin/README.md)

## Zero V · What the graph acquired

The graph stores observation columns, the learned operations and their dependencies, an executable proposal operation, private candidate branches, an executable qualification operation and the accepted history. Rust supplies the operations, candidate language, orchestration, symmetry, union and trial budget. A cold copy of the saved graph plus this operation implementation continued discovery without the original training files or a live teacher. The board adapter is still required to observe a new game.

Each history supplies 4,096 separate stored game prefixes, split 3,072 for discovery and 1,024 for private checks. The graph sees an earlier board and which discs later changed colour on that trajectory. It receives no stability labels, exhaustive continuations, geometric verifier, visit counts or human strategic concepts. A disc can remain unchanged in one playthrough and still be vulnerable in another.

In the first independent test, all three histories discovered the same corner condition, next a relation that consumes a neighbouring prediction. Allowing raw observations only stopped at one rule. Access to the first discovery stopped at two. Reusing the latest acquired result reached all eight layers. Recognition grew from 3,191 correct discs at step one to 7,445 at step two and 15,806 at step five across 1,024 games. No counterexamples appeared through step five. Two histories later introduced false claims. Their final counts of refutations were 10, 0 and 20 respectively. [All revisions](results/claims.csv) · [Paired differences](results/persistence-contrasts.csv)

### Reconsidering earlier experience

After observing the first exam failure, we added a veto based on eight additional snapshots from each **same stored path**. The primary examples, candidate language and scoring stayed fixed. No refutations from the exam went into the graph. The change used more observations per trajectory and more storage. The first history's compressed repository grew from roughly 2.8 to 8.8 MiB. Rediscovery used three histories. They chose identical predicates, so the results below count each exam board just once.

| Independent second exam | Correct claims after eight applications | Refuted | Permanent discs available |
|---|---:|---:|---:|
| Repeating the second predicate after the first discovery | 17,875 | 0 | 41,283 |
| Reconsidered graph | 19,038 | 0 | 41,283 |

The second exam used 512 random and 512 edge-biased games at four empty cells. The paired gains per board over repeated use of the second predicate were 1.082 [1.013, 1.151] and 1.189 [1.118, 1.261]. Disabling just node 305 in the saved graph lost exactly 554 and 609 correct claims. Removing node 300 lost the entire capability. [Second exam](results/challenge.csv) · [Intervals](results/challenge-contrasts.csv) · [Every single-node intervention](results/surgery.csv)

The eight layers use three distinct symmetric predicates. The sixth consumes two earlier predictions. The others include repeated applications of the same relation. An acquired computation has become an operand in subsequent discovery. Neither the iteration machinery nor the monotone accumulation policy was invented by Zero. Union with the parent preserves prior claims by construction, including false ones.

### A larger challenge

The fixed eight-layer program was assessed again on 16,384 four-empty and 1,024 six-empty boards. The independent enumerator visited 1,037,562 nodes including 106,861 passes, and reached 312,700 terminal paths. A single flip in any continuation refutes a claim, even if the disc later changes back.

| Distribution | Boards | Correct | Repeated-rule control | Permanent |
|---|---:|---:|---:|---:|
| Four empty, random | 8,192 | 145,873 | 137,369 | 319,982 |
| Four empty, shifted | 8,192 | 153,517 | 144,033 | 336,993 |
| Six empty, random | 512 | 7,452 | 7,048 | 14,492 |
| Six empty, shifted | 512 | 7,959 | 7,513 | 15,590 |
| Total | 17,408 | 314,801 | 295,963 | 687,057 |

Neither arm produced a refutation on those boards. Exhaustive continuation verification applies only to each tested position. These observations do not prove the rule for all Othello boards. [Stress evidence](results/stress.csv)

### Recovery through a graph edit

Two original histories contained the revised computation already, on a rejected private branch. In each case, changing one predicate body reproduced the revised graph's final predictions on all 1,024 second-exam boards. Editing node 305 in the first history kept its later dependents intact, removed ten false claims and cost six valid claims. Changing node 307 in the third history removed 25 false claims, sacrificed 1,137 correct claims and added 740. Undo restored every original output. This was retrospective surgery. The actual proposal choice in the reviewed learner used the stored observations alone. [Recovery pins and effects](results/restore.csv)

## Zero IV · ACQUIRE-001–008

### Capacity versus learning

ACQUIRE-001 and 002 isolate the earlier 106 Guided repairs, 903 previously correct decisions and 15 other misses. Only 57 of the 106 specific Guided corrections appeared among Direct's leading pair of proposals. The following fitting tests use historical labels solely for diagnosis and export no coefficients. A positive unit margin is required. The optimiser minimises the sum of board-level nonnegative slack. Counts at a positive optimum need not be the largest attainable number of correct decisions.

| Simultaneous requirements | Existing 263 binary inputs | 11 score inputs alone |
|---|---|---|
| Prescribe all 106 Guided corrections | Feasible | Positive minimum slack |
| Keep optimal outcomes for those and all 903 earlier successes | Feasible | Positive minimum slack |
| Prescribe those corrections and every exact incumbent choice on the 903 | Positive minimum slack | Positive minimum slack |

The middle test pushes an optimal action above all outcome-inferior actions. It permits other equally good moves. Adding the 11 scores to the 263 flags still failed exact imitation. Adding 4,096 generic products yielded a feasible witness for all 3,261 exact inequalities. This establishes in-sample capacity. It gives no guarantee that a search teacher can convey the distinctions. [Feasibility](results/feasible.csv) · [Historic cases](results/diagnosis-ids.csv)

### After teaching stopped

ACQUIRE-003 through 006 used 18,432 independent trajectories across three histories. A 100-simulation Guided investigation per board yielded 1,843,200 teaching simulations in total plus 192 repeated consistency checks. The stored observations and visits were sealed. The offline process could read only the frozen feature files. All arms selected the existing Direct incumbent in their shared first assimilation pass. Twelve subsequent cycles used four private offers per wave, eight increments per offer and four step scales. The promoted arm could make accepted predicates available for new conjunctions and exclusions. The flat arm could still benefit from earlier scores. It could not use new terms as operands. The atom-only control screened fewer candidates. [Private results](results/practice.csv)

| Method | Changes on fresh exam | Corrected | Spoiled | Net percentage points, paired 95% interval |
|---|---:|---:|---:|---|
| Promoted terms | 137 | 35 | 6 | +0.236 [0.127, 0.345] |
| Flat products | 82 | 20 | 3 | +0.138 [0.059, 0.218] |
| Atomic | 12 | 5 | 1 | +0.033 [−0.007, 0.072] |
| Untargeted repetition | 2 | 0 | 0 | 0 |
| Withhold initial training misses | 0 | 0 | 0 | 0 |

The 4,096 independent six-empty games were scored under three fits. Average within board before estimating paired uncertainty. The promoted arm improved from 10,797 to 10,826 optimal decisions across 12,288 assignments, or 87.87% to 88.10%. The three fits gained 8, 14 and 7 decisions. A shifted panel of 1,024 games showed +6 net decisions for promoted and +7 for flat. The modest first-panel advantage of promotion over flat did not replicate. Disabling all nested terms helped two decisions net in the first fit and cost twelve and three in the other two, with zero pooled net difference under shift.

Sixteen additional proposal seeds on the same histories all improved on the first pass. The median gain on the main panel was 24 assignments, range 14–34, versus 18, range 6–33, for flat. Reusing the same training histories and exam does not provide sixteen independent replications. The one predeclared primary comparison is promoted versus the common pass on fresh boards. Other contrasts are exploratory. Intervals are normal approximations across paired boards or openings and do not quantify variation across future training histories. [Main contrasts](results/paired.csv) · [Flat comparison](results/contrasts.csv) · [Restarts](results/sensitivity.csv) · [Removals](results/removal.csv)

### Retention and competitive play

ACQUIRE-007 saw 40 first gains, zero recoveries of intervening losses and 11 losses over successive promoted revisions on the main panel. Six previously correct assignments remained lost at the end. On the historical examination, fit 0 repaired one of the 106 and spoiled four of the 903. The flat fit repaired three and spoiled three. This is a failure of lossless move consolidation. [By wave](results/endgames.csv) · [Historical assessment](results/historic.csv)

ACQUIRE-008 used 64 fresh matched openings, half at 16 plies and half at 24 with a search-generated continuation, both colours, three fit histories and eight players. All 6,144 assignments replayed legally. All eight arms produced identical game paths within each match assignment. The common scores were **70.57% against UCT 100** [65.53%, 75.61%] and **21.48% against book-free Edax level 1** [16.72%, 26.25%]. The Edax milestone remains open.

No proposed early-phase change passed private selection in the main promoted and flat arms. Each adjusted relative scores on all 308 non-forced six-empty turns they reached in competition. Neither changed the leading action once. The match is consequently evidence of minimal behavioural reach on this population. [Results](results/cup.csv) · [Match audit](results/match-scope.csv) · [Graph parity](results/cup-parity.csv)

### The graph move experiment also failed to transfer

The separate Zero V move learner created 723 private trial branches in 18 graphs. The score-fitting versions accepted 108 revisions, reaching depth three in all promoted histories, but changed no fresh leaders. Decision-directed versions accepted zero revisions. All 1,544 graph-arm six-empty decisions in the games matched native execution. These are distinct from the successful persistence observer and from the ordinary offline Python learner. [Graph depth](results/graph-growth.csv) · [Branches](results/branches.csv)

## What to test next

Use fresh autonomous Othello game trajectories to test a consumer of the newly acquired persistence distinctions. Keep the observer frozen. Compare a player allowed to query node 305 with the same player receiving only the repeated relation. Log exposure, changed top moves, corrected decisions and regressions before a larger Edax match. Separate improvements in inference from improvements in action selection.

This research is local only. Championship players, protected populations, production sites, other projects and the Knotrail implementation are unchanged. No model was promoted.

## Run record

The local run took about 100 minutes wall time including implementation, workload pauses and verification. It finished the declared 12 waves and all 16 supplemental restarts before the three-hour ceiling. Timed Python update loops used 251.8 CPU seconds for the main run and 2,532.1 CPU seconds including restarts. These figures exclude evidence collection, initial fitting, graph execution, compilation and assessment. The largest worker-group RSS observed in the periodic guard log was 998 MiB. Free disk stayed above 115 GiB. The study directory occupies about 76 MiB and the local scratch build about 4 MiB, excluding Git storage and earlier shared dependencies.

Rust formatting, Clippy with warnings denied, Python formatting and lint passed on the research code. A second run reproduced the qualification tables, including every stress sample. History zero was independently rebuilt from sealed files, reproducing all six move graph traces, both chained persistence traces and all promoted six-empty checkpoints. The study includes 30 compressed local graph repositories. [Replay instructions](reproduce.md) · [Integrity manifest](SHA256SUMS)
