# Can Zero finish a strategy against every legal defence?

Connect Four · RETAIN-016 to RETAIN-022 · 28 December 2026

**Sixteen of the 27 guaranteed wins that Zero lost still passed our old test.** The original test checks that Zero preserves a winning position at every step along one chosen defence. A fixed policy can do that and still fail against a different reply. The [interactive case](case.html) lets you change the first reply and disable either of two learned computations.

All counts over three seeds pool seed-position pairs unless labelled as means. The same boards recur across seeds. Only game rules, observations, self-play and search enter training. All solver checks run externally. The populations are open diagnostics, and the sealed set stayed closed.

## What the original 152 losses mean

The [previous experiment](../future/README.md) compared the starting policy with its descendant after 100 uniform-replay updates. The original continuation benchmark checked one defence per task, favouring replies that delay a win. The starting player completed 293 of 900 lines. The final player completed 206. It lost 152 earlier successes and gained 65.

### Conditional risk

The denominator at a turn is the number of **previously completed cases still in play and still winning** when the final player reaches that turn. Include eventual successes. Exclude earlier failures and games that have ended. In the last column the endpoint average has its own denominator. Turns belong to Zero alone.

| Turn | Final reached | Failed | Completed here | Failure rate | Average failed / reached |
|---:|---:|---:|---:|---:|---:|
| 1 | 293 | 40 | 0 | 13.65% | 12 / 293 |
| 2 | 253 | 37 | 6 | 14.62% | 18 / 281 |
| 3 | 210 | 23 | 2 | 10.95% | 11 / 257 |
| 4 | 185 | 18 | 12 | 9.73% | 10 / 242 |
| 5 | 155 | 10 | 15 | 6.45% | 4 / 218 |
| 6 | 130 | 12 | 23 | 9.23% | 6 / 196 |
| 7 | 95 | 8 | 19 | 8.42% | 3 / 157 |
| 8 | 68 | 4 | 17 | 5.88% | 1 / 124 |
| 9 | 47 | 0 | 16 | 0% | 2 / 89 |
| 10 | 31 | 0 | 14 | 0% | 0 / 55 |
| 11 | 17 | 0 | 6 | 0% | 2 / 40 |
| 12 | 11 | 0 | 10 | 0% | 0 / 18 |
| 13 | 1 | 0 | 1 | 0% | 0 / 2 |

The 75 losses from decision three onwards reflect repeated opportunities for a mistake. The data show no steady rise in per-turn risk. Survivors differ from the original cohort, and late denominators get small. Restoring the earlier continuation recovered 94 of 112 sampled losses where the first decision still preserved a win (83.9%).

### A stronger test for direct policies

At each Zero turn, execute exactly the frozen deterministic policy. At each opponent turn, enumerate every legal reply. Stop a failed case as soon as a response sequence produces a draw or loss. A success requires wins on every branch. The game ends after at most 42 moves. The evaluator uses a limit of five million policy calls per case, returning unknown on exhaustion. **All 32,400 evaluations resolved.** The counterexample columns use one-based moves in alternating order beginning with Zero. Rust replays each witness against the frozen policy and the independent audit checks legality and terminal outcome.

| Policy on the original 900 cases | Guaranteed | Gained from start | Lost from start |
|---|---:|---:|---:|
| Start | 55 | — | — |
| Final uniform | 36 | 8 | 27 |
| Endpoint average | 54 | 11 | 12 |
| 1% moving average | 59 | 14 | 10 |

Of the 27 lost guarantees, two failed at the first decision, nine failed later on the sampled defence, and 16 completed that defence. In **25** the first move remained theoretically winning. Keeping the final opening and restoring the original policy on every later turn recovered **20 of those 25** against all defences. Restoring only the original opening recovered five of the 27. Three cases recovered under either switch. See the [original cohort and both switches](proof-original.txt).

This demonstrates a regression in continuation behaviour. Multiple later opportunities to make an error could produce it even in a policy with no memory. The result alone cannot establish that Zero previously represented a strategy as a single multi-turn computation.

## RETAIN-016 · Can we reproduce the value of a group?

For each of three seeds and generations 8, 11 and 15, collect 48 eight-decision fragments from self-play. Use exactly the same 384 unique positions under each grouping. Sequence keeps contiguous plies. Random permutes positions. Terms greedily clusters by Jaccard overlap of templates that favour the search-preferred move over at least one other move. This is activation overlap, not a causal dependency proof.

Compare 24 pairs of groups in each window. Each private branch gets 56 common lessons plus its eight candidates twice, then two common batches of 64. All updates use two passes. Read each final private revision back and assert the shared published tip remains unchanged. Score against the frozen parent with both colours on two sets of 256 roots. Cross two training sequences with the two root samples. Repeat from a fresh stream. This gives 5,184 private endpoints and 5,308,416 game outcomes across both runs.

| Grouping | Different training and test, first run | Same comparison, repeat | Only test changes, repeat | Only training changes, repeat |
|---|---:|---:|---:|---:|
| Contiguous | 0.026 | 0.039 | 0.295 | 0.090 |
| Shared activations | 0.081 | 0.106 | 0.394 | 0.091 |
| Random | 0.021 | 0.109 | 0.281 | 0.065 |

Entries are Pearson correlations of the paired terminal score differences. Pool both diagonals of the crossed design. They share training windows and are dependent. One diagonal for shared activations looked encouraging at 0.186 and 0.195. The other was −0.017 and 0.026. Changing both training and test still produces unreliable rankings. No new admission predictor was trained. [First run](groups-1-8.txt) and [replication](repeat/groups-1-8.txt) include group membership, both point totals in half-point units and private revision IDs.

## RETAIN-017 to 019 · Learn a relationship across decisions

Use the earlier endpoint average as the fixed direct player. A new coefficient can change the score of a candidate move when three learned templates fire together, at the player's previous action, the actual opponent reply and the current candidate. The runtime carries one earlier board. The two observed moves follow from the difference between that board and the current board. No future move is searched. The first decision remains identical across methods.

The learner samples actions from 100-simulation self-play, then ranks combinations by the squared residual gradient divided by regularised curvature. It considers up to 24 high-variance earlier and reply features and 64 commonly distinguishing candidate features. At least 64 examples must distinguish a move. It fits 32 selected coefficients in 60 regularised updates on 8,192 continuation decisions. Half uses the first 4,096. The base weights stay fixed. Training uses visit shares, with terminal consequences measured separately. The coefficients are experimental Rust computations saved in [rule tables](rules-2.txt), not a new engine format.

Replay learns current-move weights on the same trajectory data. Reply adds only the opponent observation. Shuffled permutes the two earlier observations together during training. Sequence uses the actual history. All fitted controls have 32 coefficients. Candidate discovery costs differ.

| Direct policy | vs MCTS 100 | Sampled wins / 900 | Guaranteed / 900 | Won after preferred reply / 3,072 | Won after every first reply / 3,072 |
|---|---:|---:|---:|---:|---:|
| Base | 43.70% | 354 | 70 | 1,189 | 479 |
| Replay | 43.53% | 342 | 68 | 1,208 | 481 |
| Reply | 43.89% | 352 | 69 | 1,209 | 485 |
| Half | 43.66% | 350 | 67 | 1,197 | 476 |
| Sequence | 44.07% | 352 | 67 | 1,212 | 478 |
| Shuffled | 43.56% | 344 | 68 | 1,213 | 482 |

[Matches](conditional.txt) cover every four-move sequence in both colours, 4,802 games per seed and method, using one opponent stream. Separate [sampled continuations](continuations.txt) and [complete defence checks](proof.txt) use 300 fresh tasks per seed. The last two columns come from a third experiment. For each seed we sampled 1,024 roots, fixed the first action and tried every legal first reply, 20,937 branches in total. Thereafter the opponent used the fixed direct base policy. The preferred reply was the most visited by 100 simulations. Winning after every first reply against this particular later opponent is weaker than a guarantee against every future reply.

Sequence altered 509 next moves across those branches. It gave up three of the base player's complete guarantees and gained none. The small match lead is insufficient to claim a general advantage.

### An intervention that distinguishes a move from a strategy

On seed 2 task 0, Zero chose column 3. The opponent played column 4. The base policy then chose column 2 and gave up the win. The conditional policy chose column 4 and completed the benchmark line in six decisions. Removing either relationship 9 or 28 individually restored the losing choice. They read different earlier patterns, 25 and 31, and share reply pattern 4 and move pattern 125. These identifiers start at zero, while displayed columns start at one.

Across the [28,800 single removals](ablations.txt), four changed sampled success or failure, on two cases. The [changed decisions](changed.txt) are stored in zero-based engine coordinates. The [interactive reconstruction](case.html) independently recomputes each recorded move and shows a legal counterexample for each available initial reply and each intervention. Even with both relationships active, later choices leave the game vulnerable. This is evidence of causal influence on a continuation, with no demonstrated mastery of the full strategy.

## RETAIN-020 and 021 · Fast updates and slow consolidation

Reopen the 100 Uniform policy updates for each of the three generation-15 pilots. Track the experimental player and several separate consolidated copies. No consolidated copy changes the original training stream. Each moving average starts at the initial policy and takes the indicated fraction of each new fast weight. The mean includes all 101 versions. Anchored combines the initial policy and that mean equally. The per-term rate is 0.5% plus 4.5% times absolute net movement divided by accumulated absolute movement, so inconsistent terms change slowly. The endpoint average is a standard control in the runner and must match the previous saved file exactly.

| Method at step 100 | MCTS 100 | Solved / 742 | Doubles / 300 | Sampled wins / 300 |
|---|---:|---:|---:|---:|
| Start | 39.61% | 515.7 | 132.0 | 105.3 |
| Fast | 39.92% | 505.3 | 165.7 | 87.7 |
| Endpoint average | 44.34% | 521.0 | 150.3 | 104.7 |
| 1% moving average | 44.51% | 520.0 | 154.0 | 106.3 |
| 5% moving average | 42.28% | 513.0 | 166.0 | 89.0 |
| 20% moving average | 40.94% | 512.3 | 167.0 | 92.3 |
| All versions | 43.59% | 515.7 | 156.7 | 91.3 |
| Per-term rates | 44.06% | 516.3 | 156.0 | 100.0 |
| Anchored | 43.53% | 519.3 | 148.3 | 104.3 |

The [screen](scores.txt) includes steps 25, 50, 75 and 100 on a shared open assessment. The 1% average was selected for replication.

### Frozen follow-up

New position streams 993020–993021 exclude the first assessment, recorded training roots and earlier diagnostic ledgers, up to reflection. The [first match stream](confirm/scores.txt) and [two further streams](confirm/repeat.txt) use all 2,401 four-move sequences and both colours. Each method played 43,218 games. They reuse the same three training histories. Position metrics below are seed means except for the last column, which is pooled.

| Method | Seed 1 | Seed 2 | Seed 3 | Mean | Solved | Doubles | Sampled wins | Guaranteed / 900 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Start | 29.75% | 41.66% | 48.93% | 40.11% | 537.0 | 126.7 | 104.7 | 63 |
| Fast | 31.88% | 36.81% | 50.10% | 39.59% | 533.0 | 167.7 | 76.3 | 32 |
| Endpoint average | 34.52% | 44.28% | 54.82% | 44.54% | 549.0 | 152.7 | 98.3 | 60 |
| 1% moving average | 35.15% | 44.72% | 56.00% | 45.29% | 549.7 | 151.0 | 95.3 | 62 |

The slowest moving average improved match scores across the three seeds relative to both endpoints. Its small advantage over the two-checkpoint average needs further replication. The [complete defence ledger](proof-slow.txt) shows 51 of 63 starting guarantees retained, 12 lost and 11 acquired. A net loss of one hides substantial turnover.

## RETAIN-022 · Joint policy and evaluation evolution

Reopen six completed 100-generation joint histories, seeds 101–103 with either three or six generations of replay, 100 self-play games and 100 simulations per search. These are different training budgets from the policy-only study. Reconstruct separate consolidated players from generation 25 onwards. Align templates independently in policy and value, assign zero to missing terms and average the value bias before the output nonlinearity. The endpoint control averages generation 25 with the current player. The slow player follows 2% of each revision. This is retrospective qualification. Neither consolidation method controlled data collection.

| Version | Direct vs MCTS 100 | Guided vs MCTS 100 | Guided solved / 742 | Guided doubles / 300 | Guided sampled wins / 300 | Direct guarantees / 1,800 |
|---|---:|---:|---:|---:|---:|---:|
| Generation 25 | 18.97% | 73.64% | 620.3 | 278.7 | 180.5 | 20 |
| Generation 100 | 34.86% | 76.31% | 623.5 | 222.8 | 186.7 | 53 |
| Endpoint average | 35.86% | 79.89% | 634.7 | 260.3 | 192.8 | 44 |
| 2% moving average | 36.33% | 80.28% | 637.2 | 253.8 | 196.7 | 51 |

[Match scores](joint.txt) use 150 paired openings per history and method. Guided play spends 100 simulations per decision. Equal-time performance is unmeasured. Exhaustive verification applies only to deterministic direct policies. The [full checks](proof-joint.txt) show that the 2% average retained 10 of 20 original guarantees, lost 10 and acquired 41. This is evidence of net acquisition alongside forgetting. Performance has yet to meet the cumulative learning criterion.

## Reproduction and limits

Run the following from the repository root to audit saved records and regenerate the viewer.

```sh
python3 scripts/strategy-audit.py
python3 scripts/strategy-case.py
```

For a full rerun, use the original [future-value study](../future/README.md) exports and Uniform Knotrail histories, pilot lessons and [six joint histories](../retention/README.md) with their recorded root list. Use fresh directories.

```sh
WORK=work/strategy-new OUT=results/strategy-new THREADS=8 scripts/strategy.sh
```

The [runner](../../scripts/strategy.sh) generates new private trials and reads existing training histories. [Implementation](../../src/bin/zero/retain/rehearsal/future/strategy/) and [independent audit](../../scripts/strategy-audit.py) are included. A few one-line defence checks exceeded one million solver nodes. Those checks retried with a 32-million-node ceiling and the same defence randomness. Exhaustive fixed-policy checks use a separate verifier with no search or solver inside the player. None exhausted the final five-million-call ceiling.

For the next experiment, learn from groups of alternative self-play continuations with a shared parent. Compare with the 1% moving average and endpoint average under matched budgets. Retain the separate direct-policy guarantee test as an external assessment. Keep its boards, counterexamples and solved labels outside fitting and qualification decisions during training.
