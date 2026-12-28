# Can Zero keep what it learns?

**A single policy passed the three original targets.** On training seed 3, replaying older experience alongside recent games produced a direct player that scored 54.88% against MCTS 100, kept the solved outcome on 536 of 742 positions and created double threats on 150 of 300 tasks. It uses the same 240 spatial templates as generation 15. Only the weights changed.

[Explore the lost decisions offline](explorer.html) · [Download the selected move policy](models/3-confirmed.policy) · [Read the confirmation protocol](confirmation-plan.md)

The target is a conjunction. The same policy must reach 52.14% against 100 simulations, 533 correct solved decisions and 149 double threats at comparable cost. The stronger research goal is accumulation across training seeds, position populations and extended training. The evidence below separates these claims.

## The original loss, revision by revision

The unit of analysis is a learned move policy taken from the end of a generation in [Knotrail history](history.txt). Each row below is a distinct published policy. Generation 15 retained the generation 14 policy. Each match score uses the same 24,010 games as the earlier investigation, with a draw worth half a point. Both colours play all four-move sequences on five random streams. Sequences can transpose to the same board. Zero makes one direct decision from the current board.

| Generation | Terms | Points vs 100 | Solved / 742 | Double / 300 | First losses among the 202 |
|---:|---:|---:|---:|---:|---:|
| 5 | 136 | 52.14% | 517 | 149 | — |
| 6 | 168 | **53.89%** | 526 | 148 | 77 |
| 8 | 184 | 51.79% | 529 | 141 | 40 |
| 11 | 208 | 49.58% | 531 | 133 | 34 |
| 13 | 240 | 49.83% | 527 | 134 | 24 |
| 14–15 | 240 | 49.11% | **533** | 132 | 27 |

Generation 5 had originally been selected against MCTS 30. Replaying the intervening revisions against 100 reveals a higher peak at generation 6. **The largest number of first losses occurred in the revision with the strongest match score.** Generation 11 first fell below half. No single revision explains all of the decline.

### Four kinds of retention

1. **Structure.** All 136 earlier terms survived. The audit checks index, birth generation and exact template across each adjacent pair. A change in identity aborts this attribution method.
2. **Activation.** All 136 fired on at least one tested board. Identical predicates at an identical legal move have identical truth values. This rules out deletion and changes to the activation function on fixed inputs. The frequency of meeting those inputs in live play can change.
3. **Causal contribution.** Zero one weight, leave everything else fixed and rerun each test. Of the 93 early terms that helped more answers than they harmed, 49 still did so at generation 15. Only 302 of 2,278 beneficial term–answer pairs remained beneficial on the same item. Counts overlap because several terms can be necessary for one decision. These [136 ordinary terms](terms.txt) are a different population from the earlier study of eight beneficial recursive relationships.
4. **Behaviour.** Across the 742 solved positions and six open levels of 300 tasks, 202 earlier successes were lost and 187 new ones appeared. The solved gain of 16 combines 65 gains with 49 losses. The double-threat decline of 17 combines 27 gains with 44 losses. Twenty-six of the 202 losses temporarily recovered before being lost again. [All transitions](changes.txt) and [individual records](lost.txt) are available.

### What caused each lost decision?

For each loss we identify the first incorrect revision, the last transition from correct to incorrect, and the terms that shifted the score margin between the two choices. For the force-to-the-end tasks we replay the whole line against the same defender stream and identify the first divergent move. The measured effect is on the complete task.

There were 1,040 single-weight interventions and nine group interventions across the five revisions. Every change was reversed twice, once at the revision and once by subtracting the same update from generation 15 with subsequent changes intact. An added term starts at zero. This is a local intervention with no retraining. Removing an earlier update cannot reconstruct how subsequent self-play would have evolved.

| Reversal that rescued the first loss | Answers |
|---|---:|
| Existing weight changes alone, with added terms retained | 75 |
| Added terms alone, with existing weight changes retained | 75 |
| Either group independently | 20 |
| Neither group independently | 32 |

On 126 items at least one individual reversal worked at the first loss. On 59 items some single reversal from that revision worked at generation 15. Only 46 items had the **same** single reversal work at both times. The [interventions](interventions.txt) include collateral losses, gains and net effects across the whole battery.

For a concrete example, open [double-threat task 1452](explorer.html). Generation 6 switched from column 6 to column 4. New term 158 moved their relative scores by 0.568. Reversing that addition restored this task both at the time and at generation 15. Applied to generation 15 it restored ten of the 202 lost answers and spoiled four of the 187 gains. Across the entire test battery it helped twelve answers and hurt eight. The explorer uses columns 1–7. Raw files index columns, terms and questions from zero.

### What actually cost points in games?

On [paired game replays](game-changes.txt), 5,233 outcomes deteriorated between 5 and 15 and 4,486 improved. For each deterioration we located the first score below the generation 5 result. We replayed that revision with its first divergent move forced back to the preceding policy's move, then let the newer policy play the rest. This improved 4,212 outcomes relative to the first drop and restored at least the generation 5 score in 4,136. The experiment conditions on a known decline and fixes the random stream. It cannot establish that the old move is best against a different opponent.

[Game records](game-losses.txt) use half-points 0, 1 and 2 in order of generations 5, 6, 8, 11, 13 and 14. Even game indices put Zero first. The [position table](game-positions.txt) gives the board at divergence, reversals restoring the previous move and the largest positive contribution to the margin shift.

## Five separate interventions

The experiments leave the training repositories unchanged. Each ordinary candidate was admitted as a private Knotrail trial, read back and checked for equality while the published tip remained fixed. The contextual tree references two saved policies outside the graph. No solved answers, tactical labels or opponent match scores enter fitting. The original loop already replays three generations. For seeds 2 and 3 the historical window is games from generations 2–4. Seed 1 had an empty policy at generation 5, so its anchor is its first learned policy at generation 7 and its window is 4–6. The recent window is 12–14 throughout.

* **RETAIN-001** refits the generation 15 vocabulary, starting with early weights and zero for later additions. Four Adam passes see 6,000 early and 6,000 recent visit distributions. The matched refit sees 12,000 recent examples with the same vocabulary, initialisation and optimisation budget.
* **RETAIN-002** restores the early weight of each term whose removal from the early expert reduces average search support for its chosen move on 2,400 historical validation examples. This freezes 16, 39 and 101 weights respectively. Simultaneously restoring individually helpful terms proved destructive.
* **RETAIN-003** considers one weight at a time in index order, reverting to its early value or zero for a new term. It keeps an edit only when historical support improves and recent support holds on 2,400 validation examples from each window. This procedure repairs a fitted policy without changing its vocabulary.
* **RETAIN-004** fits a decision tree on disagreements using the balanced sample. Each split tests whether an existing template activates at any legal move. Up to four splits choose which of two direct policies to execute. The regression target is the difference in search visit shares for the two choices. Each child requires 64 examples. The tree stores both policies and evaluates one per move.
* **RETAIN-005** chooses among the original published checkpoints. It maximises recent support subject to historical support within one percentage point of the anchor or better and a term budget no larger than generation 15. It chose generations 15, 15 and 13. This is retrospective qualification of existing holders.

Support means the fraction of teacher visits assigned to the policy's chosen move. The arms test different mechanisms against the same histories. Only the replay and recent-only refits match optimisation budgets exactly. The first comparison uses a fixed training order. All matches in the first two columns use 24,010 games per seed against MCTS 100.

| Policy | Seed 3 | Three-seed mean | Seed 3 solved | Seed 3 double | Old losses recovered / later gains lost, seed 3 |
|---|---:|---:|---:|---:|---:|
| Generation 15 | 49.11% | 39.93% | 533 | 132 | 0 / 0 |
| Recent refit | 47.43% | 38.96% | 530 | 121 | — |
| 001 Replay | **53.76%** | **42.46%** | 533 | 147 | 76 / 54 |
| 002 Protection | 25.20% | 27.57% | 494 | 66 | 38 / 81 |
| 003 Selective revision | 49.07% | 39.77% | **536** | 129 | 39 / 35 |
| 004 Contextual activation | 50.91% | 40.07% | 529 | 141 | 42 / 38 |
| 005 Qualification | 49.83% | 40.17% | 527 | 134 | 41 / 25 |

Replay beat the matched recent refit in each seed. Contextual routing helped the strongest seed but averaged only 0.14 percentage points above the unmodified late policy. This tree sees global activation and chooses an entire policy. Finer selection among individual competing computations remains open.

[Trial identifiers](arms.txt) · [Qualification evidence](gate.txt) · [Match counts](matches.txt) · [Scores and first replication population](evaluation.txt) · [Collateral effects](repairs.txt) · [Saved policies and trees](models/)

## Did one player retain both strengths?

The first replay fit missed the original double-threat target by two. Four further fits changed only the order in which Adam saw the same examples. We also tested the mean of the five weight vectors. These tests measure sensitivity to optimisation and share a training history.

| Seed 3 training order | Points vs 100 | Solved / 742 | Double / 300 |
|---|---:|---:|---:|
| 0 | 53.76% | 533 | 147 |
| 1 | 53.96% | 529 | 138 |
| 2 | 53.08% | 533 | 145 |
| **3** | **54.88%** | **536** | **150** |
| 4 | 53.12% | 528 | 138 |
| Mean weights | 54.08% | 531 | 143 |

All five exceeded the original match threshold. Only order 3 passed all three targets. [All order results](orders.txt) include a shorter screening match for the other two training seeds. The choice of order 3 was exploratory. We froze it before the [confirmation](confirmation-plan.md) and used the same order offset on all three histories. [Private trial IDs](frozen.txt) identify the saved repairs. The filename suffix `confirmed` identifies the candidate submitted for confirmation.

The selected policy recovered **89 of 202** original losses while retaining **132 of 187** later gains. It also solved 30 items both originals missed and lost 22 both got right. Even a pass on all three aggregate targets leaves considerable turnover. The [answer ledger](answers.txt) and [interactive explorer](explorer.html) show this per decision.

### Fresh match streams

Each four-ply score aggregates 24,010 games on streams 82001–82005. The six-ply check uses a separate sample of 2,401 paired sequences on stream 93702. Neither match protocol guarantees novel boards throughout a game.

| Training seed | Early | Late | Replay | Replay at six plies | Late at six plies |
|---|---:|---:|---:|---:|---:|
| 1 | 10.71% | 29.35% | 31.53% | 30.39% | 28.30% |
| 2 | 30.66% | 41.14% | 42.65% | 36.68% | 36.23% |
| 3 | 51.65% | 48.68% | **54.79%** | 49.41% | 46.18% |

Replay improved on the last holder in all three seeds. Only seed 3 beat MCTS 100. The five fresh seed 3 scores were 55.14%, 55.14%, 54.50%, 54.04% and 55.13%. [Match counts](confirmation-matches.txt) total 12,521 wins, 1,269 draws and 10,220 losses for that policy on four-ply openings. Mean CPU time per move was 2.36 µs versus 2.53 µs at generation 15 and 1.49 µs at generation 5. Under concurrent load these are approximate. The repair kept 240 terms, occupying 16,006 bytes as text versus 15,973 late and 8,926 early.

### Unseen positions

We replayed the training games, excluded observed boards and their horizontal reflections, and excluded prior evaluation roots. These exclusions cover the three mixed pilots and all six long runs. A first independent sample used seeds 97201 and 97202. After candidate selection a second sample used 98201 and 98202, excluding the first sample as well. Each contains 742 nontrivial solved positions and 300 tasks per level. The disjointness guarantee applies to roots, since forcing continuations can revisit other states. The project's reserved sealed tactical benchmark stayed closed.

| Seed | Solved early → late → replay | Double threats early → late → replay |
|---|---:|---:|
| 1 | 426 → 484 → **488** | 90 → 122 → **127** |
| 2 | 453 → **493** → 477 | 134 → 157 → **164** |
| 3 | 511 → **537** → 528 | 139 → 125 → **141** |

On this [second population](confirmation.txt), seed 3 improved double threats and match strength but trailed the late holder by nine solved answers. It also forced 110 long wins against the late holder's 122. Seed 1 exceeded both local baselines on the three primary capabilities but remained well below the absolute playing target. These are internal checks on fresh samples. Independent sealed verification and training-seed replication of the full target are outstanding.

## A hundred generations

Three new seeds (101, 102 and 103) each ran two actual self-play loops from scratch, with the usual three generations of replay or six. To make six full runs practical, each generation used 100 games at 100 simulations per move, one growth round per component and 25 opening pairs for qualification. Half the games used mixed starts. The original pilots used 600 games at 300 simulations. The longer replay window increases examples and fitting work. This estimates the effect of changing the loop's window under a fixed self-play budget. It does not isolate replay diversity from extra computation.

[All distinct policy revisions and checkpoints](long.txt) give scores against MCTS 100. The six scheduled checkpoints use all 2,401 four-ply pairs, other changes use 300 pairs, and all use stream 93700. A zero-term policy takes the first legal move. The table shows means over the three seeds, with solved and tactical counts on the first fresh population.

| Generation | Three-window score | Six-window score | Six-window solved | Six-window double | Six-window prepared wins | Six-window terms | Mean repository MB |
|---|---:|---:|---:|---:|---:|---:|---:|
| 5 | 7.68% | 4.09% | 359.0 | 91.7 | 98.3 | 8.0 | 1.33 |
| 15 | 10.91% | 15.83% | 467.3 | 133.0 | 129.3 | 42.7 | 6.40 |
| 25 | 20.63% | 18.99% | 481.7 | 143.0 | 127.7 | 69.3 | 12.30 |
| 50 | 29.77% | 33.68% | 510.3 | 146.0 | 116.7 | 152.0 | 32.97 |
| 75 | 29.36% | 32.36% | 510.0 | 139.7 | 115.0 | 224.0 | 56.22 |
| 100 | 31.57% | **36.11%** | 512.7 | 133.3 | 106.7 | 290.7 | 86.08 |

All three paired runs favoured six generations at the endpoint (36.55 vs 27.28, 35.34 vs 33.60 and 36.44 vs 33.83 percent). The longer window still lost double threats and five-ply wins after generation 50. [Repository size and policy growth](storage.txt) continued throughout. Mean direct cost rose from 1.46 to 2.84 µs over that interval. We have yet to demonstrate controlled growth or sustained tactical retention.

## Next decision

Keep the production default unchanged. Test replay against a fixed-example control inside self-play, using a fixed number of historical and recent samples. Measure the earlier answers sacrificed by each update alongside new gains. The clearest failure for a qualification mechanism to catch is the simultaneous loss of earlier double threats and prepared wins while overall match scores rise. Use held-out self-play evidence for decisions and reserve fresh external assessments for verification.

## Reproduce

From the repository root, the selected player can be tested without any training repository.

```sh
cargo build --release --bin zero
target/release/zero direct-ladder --files results/retention/models/3-confirmed.policy --budgets 100 --match-pairs 2401 --match-seed 82001
target/release/zero direct --files results/retention/models/3-confirmed.policy --opponent 100
python3 scripts/retention-audit.py
```

The audit uses saved records. To regenerate the study, start with the three original pilot repositories. Running the following writes new logs, including hardware-dependent timings. The two long runs per seed use dedicated repositories under `work/retention`.

```sh
for seed in 1 2 3; do
  scripts/experiment.sh --train-only starts "$seed" 15 600
done
scripts/retention.sh all 8
```

Individual stages are listed in [the runner](../../scripts/retention.sh). The [explorer generator](../../scripts/retention-explorer.py) reads the completed audit and confirmation logs. The HTML works offline.
