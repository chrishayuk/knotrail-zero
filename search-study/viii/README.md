# Zero VIII · Counterfactual learning

[Offline demonstration](Forks.html) · [Executable notebook](Counterfactual.ipynb) · [First protocol](protocol.md) · [Reciprocal follow-up](replication.md) · [Reproduction](reproduce.md)

**A change to one proposed relationship can affect both the learner and the examples it subsequently encounters.** In these Othello experiments, letting the changed policies generate their own trajectories amplified behavioural differences. Exchanging experience let us measure that amplification. This result concerns different decisions. It provides no general advantage in strength or reliable rule for selecting useful parents.

## 001 · Undo the whole revision

Zero VII retained input material, graph fingerprints and training traces. The working databases had been temporary. We rebuilt the native repositories and compared every original and private trial pin, offer, score digest, selected proposal and term at each step. Across all 12 histories, restoring the common first block and replaying the affected three blocks reproduced the historical tip exactly. The database files shipped here were reconstructed during VIII.

For history 9 the earlier source node 1370 is imported as 4218. Its coefficient is zero. Its activation gates child 1228. The archived six-empty position 296 is retrospective. All variants play G2. After White's F8, they diverge.

| Intervention | Next action | Worst outcome from the root |
|---|---|---|
| Original revision | D2 | Win |
| Execute child unconditionally | A4 | Loss |
| Set child coefficient to zero | A4 | Loss |
| Refit without this assignment | A4 | Loss |
| Attach after refitting | A4 | Loss |
| Restore original complete repository | D2 | Win |
| Restore pre-assignment repository and replay | D2 | Win |

The original, refit, whole restore and replay were re-executed in separate native processes. The other three controls use VII's recorded interventions. The original revision, restoration and replay share tip `7586fb67ada9dc34020f357dc05126dfc2d64f6615531caef5e6a5243452e7ff`. All 42 action scores on the 22 recorded states matched the corresponding VII models. The array-board verifier independently replayed every defence and terminal disc count. [Native verification record](results/restoration.json). Replay here recomputed the entire affected suffix from the common prefix. Minimal selective descendant repair remains open.

## 002–006 · Separate importance from indispensability

We took all 27 distinct history–parent assignments with accepted conditional children in VII's future-ranked arm. They account for 53 child coefficient updates. All imported coefficients were zero and readable as activations. Each counterfactual fork removed one parent's assigned conditions before block two, preserving the proposed coordinates, qualifications, other conditions and subsequent observation order. Every block examined 64 candidates, proposed eight updates and compared three private rates. Other uses of the parent's representation were preserved. Thus we intervene on the opportunity to use a specific condition.

| Intervention relative to intact | Parents changing a decision | Changed decisions | Guaranteed wins lost | Gained |
|---|---:|---:|---:|---:|
| Release child conditions | 23/27 | 659 | 25 | 30 |
| Mute direct children | 16/27 | 179 | 11 | 15 |
| Withhold assignment and refit | 25/27 | 617 | 30 | 44 |

Decisions count parent–root pairs on a common 256-root action panel. Guarantees use a separate 256 six-empty roots with a fixed player against every legal response. Totals repeat roots and histories. In history 2, releasing parent index 83 changed zero sampled decisions, while refitting changed ten. Index 119 in history 5 gave zero and five respectively. A sample with no measured effect cannot certify functional equivalence. The traces include every changed root ID.

## 005 and 010 · What happens if experience changes too?

We preselected one assignment per history using offer order, including the known case. A is the intact learner, B the corresponding refit. A and B each play both sides from matched random starts. At each reached position a separate UCT 64 rollout teacher supplies visits. A learner receives either its own trajectory or a copy of the other learner's experience. The teacher, randomness per step, candidate menus and private rows are matched. The recipient cannot influence the supplier's future actions. These are new teaching observations.

The first four lessons used three branches. On 256 fresh middle-game positions, disagreement started at 8.07%. After four lessons it was 8.14% with both following A's evidence and 18.49% when following their own. The paired difference was **+10.35 percentage points [5.89, 14.82]**, positive in all 12 histories. The underlying boards already differed at 497 of 1,440 paired steps in the first lesson.

We then froze a reciprocal follow-up, changing opening, rollout and candidate seeds. Four branches covered both starting models on both streams for ten lessons. The common-stream comparison is the mean of AA versus BA and AB versus BB. Independent play compares AA with BB. Each rate is the fraction of a fresh common panel of 512 legal positions where the two direct policies select different moves.

| Lesson | Shared A | Shared B | Own streams | Excess disagreement, pp and paired 95% interval |
|---|---:|---:|---:|---:|
| 0 | 9.34% | 9.34% | 9.34% | 0 |
| 1 | 9.70% | 9.62% | 15.95% | +6.29 [2.66, 9.93] |
| 4, primary follow-up | 10.16% | 10.11% | 24.53% | **+14.40 [10.41, 18.38]** |
| 10 | 13.46% | 12.73% | 34.26% | **+21.17 [14.59, 27.74]** |

The difference was positive in 11/12 histories at lesson four and 12/12 at lesson ten. Starting with the *same* checkpoint and switching streams produced 34.13% disagreement for A and 34.62% for B at lesson ten. Experience alone could produce substantial divergence in this design. The contrasts include policy-dependent changes to boards and to the teacher answers on those boards. They cannot isolate a unique effect of a particular downstream example.

Each lesson imported the previous graph's executable terms, conditions and coefficients into a fresh native repository. Numeric addresses were remapped in dependency order. We checked every imported score and every final score against compiled execution on the training and private rows, 2,610,026 score comparisons. This compaction transfers executable knowledge. An uninterrupted graph with all rejected alternatives across lessons was not tested. Future lessons added ordinary terms with common menus. Autonomous invention of the intervention scheme is outside this study.

### Retention by identity

Across the reciprocal follow-up's 12 histories on 256 further six-empty roots, each count below is a history–root pair. Losses and recoveries are transition counts. New means first appearance after the initial checkpoint.

| Active learner | Updates accepted / 120 | Initial guarantees | Initial still held at 10 | New | Recoveries | Losses | Final |
|---|---:|---:|---:|---:|---:|---:|---:|
| A on A | 57 | 972 | 926 | 36 | 20 | 87 | 941 |
| B on B | 58 | 973 | 931 | 49 | 37 | 101 | 958 |

Both lost net guarantees. Retained counts permit intervening loss and recovery. These learners did not demonstrate sustained cumulative improvement.

## 007–009 · Selection and cost

A ridge model trained on the opposite six histories tried to predict private imitation benefit from seven parent descriptors available before downstream fitting. It classified 17/27 assignment signs correctly. Simply predicting no improvement also scored 17/27. The predictor recommended retaining 4/27 assignments. The private criterion favoured 10/27, of which three led in the small competitive comparison. The pool is retrospectively restricted to assignments that produced children. These experiments do not establish fully prospective selection among arbitrary candidates.

On the selected history pairs, each policy played UCT 100 on 16 fresh colour-paired starts per history. The prediction rule scored 55.34%, flat reconsideration 55.21%, temporary promotion 48.96%, intact 52.34% and the private-loss choice 51.82%. Prediction versus flat was +0.13 pp [−7.00, 7.26], versus temporary +6.38 [−1.43, 14.19]. The criterion using private counterfactuals requires extra refits. The models share evaluations when a selector chooses the same player. After the initial four lessons A versus UCT scored 53.52% and B on its own evidence 48.44%, a difference of +5.08 [−3.65, 13.81]. There were 3,168 direct game records including individual refits. These are small pilots. No playing-strength gain is established. No tournament was run for the reciprocal follow-up.

We measured 16.59 native CPU seconds for original fits, 26.92 for the 27 alternative suffixes, 13.99 for restore and replay, 34.57 for the first lessons and 83.53 for the reciprocal lessons including evidence collection and parity checks. The two native assessments used 10.24 and 1.17 seconds. The lesson streams together cost 2,580,480 UCT simulations before evaluation. The earlier VII ranking screen cost 3.77 seconds and the historical 12 future fits 19.22 seconds. The original fits above are reproductions. Avoid charging both as separate discoveries. Upstream base training, historic observation generation, database packaging, Python auditing and waiting time are outside these component totals. Lifetime efficiency remains unestablished.

### Limits and next test

All reported intervals use paired Student differences over the 12 source and target histories conditional on three shared bases and a common panel. Repeated positions are not counted as independent learner replications. The second run replicates the effect on fresh experience and evaluation, using the same starting pairs. It offers no evidence of transfer to language or unseen donor families. The replay checkpoint is local and contains unpublished research.

A useful next experiment would compare self-generated, shared and deliberately mixed experience on new donor histories. Require independent behavioural improvement and retention alongside changes in disagreement. For consolidation, preserve a pre-edit revision and replayable evidence stream. A branch can otherwise change the very examples later used to judge the edit.
