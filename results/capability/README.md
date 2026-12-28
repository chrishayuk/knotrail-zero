# Can Zero learn a whole strategy?

[Play the three handoffs or remove a computation](case.html) · [Study protocol](protocol.md) · [Six direct players](players/) · [Earlier repair study](../repair/README.md)

**A switch between two policies won three positions where either policy on its own could be defeated.** On the original panels the switch also retained all 71 reference guarantees at step 500. The independent training histories retained 68 of 80. We have a way to compose behaviours and test the result. We have yet to demonstrate reliable cumulative learning.

A guarantee means a deterministic direct policy wins against **every legal defence** from a given root. Identity is the training seed, panel and position. The 71 are pooled across three players, each with its own history. Each game uses one fixed deployment for that seed. The training loop never gets the exam positions, solver labels or exam counterexamples. All panels here are open.

## STRATEGY-006 and 007 · Qualification and the long run

A selection procedure learned which policy to use early and at what move count to hand play to the step-100 reference. That reference is the first-divergence repair from [REPAIR](../repair/README.md). We used two controls for selection. One allowed a single policy only. The other replayed the same training history without any new repair after the reference.

| Step 500 on original panels A/B, seeds 101–103 | Kept of 71 | Lost | New | Total | Points vs MCTS 100 |
|---|---:|---:|---:|---:|---:|
| Unmodified sleep | 30 | 41 | 19 | 49 | 36.249% |
| Continue from reference without further repair | 30 | 41 | 16 | 46 | 36.192% |
| Independent decisions | 40 | 31 | 25 | 65 | 34.477% |
| Shuffled sets | 37 | 34 | 25 | 62 | 34.536% |
| Joint sets | 39 | 32 | 29 | 68 | 34.689% |
| Joint sets with eight extra templates | 36 | 35 | 31 | 67 | 34.491% |
| Shuffled sets with eight extra templates | 36 | 35 | 29 | 65 | 34.807% |
| Qualified single policy | 71 | 0 | 0 | 71 | 30.598% |
| Qualified handoff | 71 | 0 | 3 | 74 | 36.605% |

Every single-policy selection at 500 fell back to the frozen reference. **None of the six final handoffs used the joint fits.** Five selected the step-zero player early. Only seed 101 used the latest unmodified sleeping player. The three additional A/B wins show that switching can produce a new guarantee even when the components are familiar. They do not establish that another 400 steps of training caused the gains.

| Seed | Early policy | Switch after this many stones | Stored terms across both | A/B kept | A/B new |
|---|---|---:|---:|---:|---:|
| 101 | Sleep 500 | 24 | 728 | 25/25 | 1 |
| 102 | Start | 24 | 612 | 12/12 | 1 |
| 103 | Start | 20 | 564 | 34/34 | 1 |
| 1 | Start | 28 | 356 | 17/24 | 4 |
| 2 | Start | 20 | 484 | 19/20 | 0 |
| 3 | Start | 28 | 500 | 32/36 | 7 |

The threshold is the only new execution rule. Each move runs one policy with zero search and no position table. Both policies occupy storage. The early policy on seed 101 loses its guarantee on A9 along the line 3121 and the reference along 211113. Switching removes both refutations and wins against all replies. The [viewer](case.html) also includes A255 on seed 102 and B224 on seed 103.

### Did the result transfer?

| Histories and panels | Original | Kept | Lost | New | Total | Retention |
|---|---:|---:|---:|---:|---:|---:|
| 101–103, A/B | 71 | 71 | 0 | 3 | 74 | 100% |
| 101–103, fresh C/D | 60 | 55 | 5 | 4 | 59 | 91.7% |
| 101–103, follow-up E/F | 80 | 77 | 3 | 4 | 81 | 96.3% |
| 1–3, A/B | 80 | 68 | 12 | 11 | 79 | 85.0% |
| 1–3, fresh C/D | 93 | 80 | 13 | 6 | 86 | 86.0% |
| 1–3, follow-up E/F | 109 | 97 | 12 | 11 | 108 | 89.0% |

On C–F the original cohort kept 132/140 and gained eight, exactly replacing eight losses. The second cohort kept 177/202 and gained 17, down eight overall. The 90% target failed to replicate. Repeated joint fitting alone produced more total wins on fresh panels in the first cohort (161), but retained only 89 of the original 140. That trade-off persisted.

At steps 100, 200, 300, 400 and 500, the first cohort held 71, 70, 72, 72 and 74 A/B guarantees. Only 66 original identities held at every sampled checkpoint. Five disappeared and came back. In the second cohort 61 of 80 held throughout those checks. We did not check between these dates.

| Independent match populations | Sleep | Early alone | Handoff |
|---|---:|---:|---:|
| 101–103, five more four-move streams | 36.316% | 36.472% | 36.492% |
| 101–103, two five-move samples | 32.997% | 33.614% | 33.826% |
| 1–3, five more four-move streams | 36.486% | 40.265% | 39.361% |
| 1–3, two five-move samples | 34.291% | 38.047% | 37.221% |

In the original comparison the handoff beat 36.25% on points. Its small lead over sleep held on only two of five further opponent streams in the first cohort. The second cohort scored 39.287% against 36.500% for sleep initially, but the early policy alone scored higher than the handoff in both follow-ups. We cannot conclude that switching reliably improves ordinary play.

Each initial score uses two streams over all 2,401 four-move sequences in both colours for each of three seeds, or 28,812 games. A draw earns half a point. Each additional stream uses the same colours and opening count. The two five-move samples are disjoint. These are repeated evaluations of the same players. All six training histories use the same exam panels.

## STRATEGY-001 and 002 · Does group membership help?

At step 100 we found sufficient sets of historical decisions for 170/172 failed training roots in the primary cohort and 199/200 in the second. The three unresolved cases are excluded. Each set restored the win against every reply when applied as local overrides to the unchanged sleeping player. Historical direct moves provided the targets. They need not be unique winning moves.

| Step 100 training cohort | Actions matched | All actions in set matched | Guarantees | Guarantees on multi-action sets |
|---|---:|---:|---:|---:|
| Primary, independent | 371/413 | 136/170 | 123 | 51/74 |
| Primary, joint | 384/413 | 145/170 | 126 | 52/74 |
| Primary, five shuffles, mean | 382.2 | 144.4 | 125.4 | 52.6 |
| Second, independent | 481/532 | 162/199 | 145 | 63/92 |
| Second, joint | 482/532 | 162/199 | 147 | 66/92 |
| Second, five shuffles, mean | 487.6 | 166.8 | 151.2 | 66.6 |

**Matching every repair action still lost 23 of 145 strategies.** For those 23, applying the learned actions only at the repair boards preserved the win. Letting the refit control all other boards exposed a refutation. Conversely, four incomplete sets still won. The corresponding counts in the second cohort were 25 and ten. A sufficient patch depends on the surrounding policy. This is why the qualification test must execute the entire strategy.

Independent fitting uses one cross-entropy per move. Joint fitting assigns a set of size n the loss n/2 × log(mean(exp(2 × move loss))). This puts more weight on the least well predicted decisions while preserving the group's total weight. Five permutations keep set sizes, row order, action labels, initial policy, parameter count and all 16 full-batch AdaGrad updates fixed. The order of membership alone changes. Always score the original sets. This tests one way of supplying relationships during fitting. There is no learned strategy identifier at inference.

On A/B the joint model scored 73 guarantees versus 73 independent and 72.8 shuffled. On C/D those counts were 82, 86 and 74. In the second cohort they were 86, 81 and 85.4 on A/B, then 88, 89 and 90.8 on C/D. These comparisons give no reproducible advantage to true group membership.

## STRATEGY-003 through 005 · Shared computations, interference and growth

The SQLite graph joins 369 training roots to 945 repair decisions and 39,024 continuation records. It records the initial refutation, the verified tree after local overrides, each term's contribution to the target versus its strongest rival, and measured effects of individual interventions on the joint fit. The exam and publication tables are separate from the fitting data. A shared response to an intervention establishes common sensitivity, without establishing that one strategy requires the other.

| Step-100 joint fit, one weight set to zero at a time | Weights tested | Changed a guarantee | Changed several | Broke some and restored others |
|---|---:|---:|---:|---:|
| 101–103 | 932 | 362 | 206 | 121 |
| 1–3 | 700 | 311 | 188 | 107 |

Reversing just the weight update instead of removing the full contribution had mixed effects for 19 and 33 weights respectively. In the first cohort 298 of 789 pairs sharing a zeroed term had at least one opposing effect. [Remove term 176 in seed 101](case.html) to see 18 strategies break and three return. This is an intervention on the step-100 joint fit, separate from the deployed handoff.

We also allowed eight new ordinary templates, discovered from the same decisions. With this larger budget the primary joint, independent and shuffled fits won 84, 82 and 81 guarantees on A/B and 79, 77 and 75 on C/D. The second cohort scored 84, 78 and 80 on A/B and 95, 102 and 93 on C/D. Adding capacity has yet to establish a consistent resolution of conflicting requirements.

## How to read and reproduce the experiment

The short fits are separate experiments. The 500-step branches all start with the same step-100 reference within a seed. Every 25 steps from 125 to 500, recheck the reference's training wins against unmodified sleep. Use the resulting common repair examples for eight passes per update. Later localisation allows four overrides and 128 attempts, limiting coverage of difficult strategies. Only the first update can add eight experimental terms, on top of at most 80 from the archived trajectory. Private Knotrail revisions use the same recorded wake and sleep inputs. Selected policies never steer subsequent self-play. This controls the experience stream and leaves closed-loop learning for a future test.

Every 100 steps, qualify on distinct historical roots, excluding repair roots and fitted decisions up to reflection. Require at least 90% of internal reference wins. Among eligible candidates select by development matches against MCTS 64 on six-move openings, first on 128 pairs and then four finalists on 512 more pairs. Test single policies and switches in steps of four stones. The [protocol](protocol.md) gives the tie breaks. This qualification threshold does not guarantee 90% on other populations.

A/B reproduce the previous 600 roots. C/D and follow-up E/F each add 600 forced-win roots after freezing players, excluding recorded training inputs, repair examples, prior panels and reflections. The exclusion covers recorded boards, without attempting to remove every transient search node. The verifier tests all defences until it proves the guarantee or produces a refutation. All 385,200 exam records resolved. The audit checks the original identities, control partitions, budgets, qualification floor and legal terminal witnesses. Packaging rechecks all 10,800 deployment verdicts, calls and refutations.

Run from the repository root. The local SQLite database is generated from the text ledgers. The builder refuses to overwrite an existing database.

```sh
test -f results/capability/capabilities.sqlite || python3 scripts/capability-graph.py
python3 scripts/capability-audit.py
python3 scripts/capability-case.py
cargo run --release --bin zero -- capability --stage play --seed 101 --moves 4342
sqlite3 results/capability/capabilities.sqlite "SELECT * FROM interference WHERE seed=101 AND term_no=176"
```

For a full rerun with the earlier local training archives, run `scripts/capability.sh`. It writes to fresh `work/capability-reproduction` and `results/capability-reproduction` directories by default. The [proofs](proof.txt), [additional proofs](more-proof.txt), [matches](matches.txt) and [follow-ups](repeat.txt) can be audited without those archives. The viewer works offline.
