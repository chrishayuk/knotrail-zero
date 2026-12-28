# Can Zero find and repair a regression with bounded memory?

28 December 2026 · Connect Four · RETAIN-006 and RETAIN-008 through RETAIN-012

Zero can detect a proposed revision that reduces agreement with historical self-play search, retrieve affected experiences, refit privately and publish a better revision. It did this in all three runs. **Agreement with earlier search still misses important losses.** All six methods ended below the starting mean on independently solved positions and on playing a forced win through to the end.

The [context study](../context/README.md) addresses individual conditional weights on a separate family of players. Here the policies start at generation 15 of the three [mixed-start pilots](../retention/README.md). The 120 updates are short policy-only trials. They do not constitute 120 full generations of joint policy, value and structure learning.

## What happened in one repair

Run 3, step 18 of [Both](3-Both.txt), the first qualifying example in that run. The two measurements are mean visit shares assigned by the saved search to the move the direct policy selects.

| Private comparison | Current held-out experience | Historical held-out experience |
|---|---:|---:|
| [Published player](3-before.policy) | 61.24% | 49.18% |
| [Proposed update](3-proposal.policy) | 63.07% | 48.09% |
| [Repair selected for publication](3-repair.policy) | **64.05%** | **49.41%** |

The proposal reduced teacher support on 26 archive entries. The [128 retrieved experiences](3-example.txt) included nine of those, two from random sampling. The repair started from the published player and fitted the new and retrieved examples together. It restored the historical mean. Individual decisions can still be lost. Only the historical check and current check determine publication. Neither solved answers nor match scores enter the loop.

Across 360 attempts under Both, 14 published repairs met this criterion (8, 4 and 2 per seed). The criterion requires a drop on historical evidence for the proposal, followed by a published repair at least level with the previous historical mean. It does not identify which retrieved example caused the repair. There is no same-step counterfactual controlling for the larger update and different fit order.

## Fixed training budget

Each of six methods ran for 120 steps on each of three seeds, giving 2,160 proposals and 2,160 alternative repairs. The methods generate their own trajectories under matched random streams. They can encounter different boards after the first accepted change.

- The move vocabulary stays fixed at 168, 232 and 240 terms respectively. Every step generates 320 decisions in 40 groups of eight, with 100 search simulations per decision, a learned prior and rollout leaves. The continuation samples root visits. Restart from a random legal start at terminal, forced or split-crossing positions. These are truncated self-play sequences.
- A stable hash groups a position and its reflection. There are 256 fresh fit examples and 64 fresh qualification examples per step. A further 256 fixed historical examples from the pilot holdout serve as the anchor. The archive starts from the matching training periods, generations 4–6 for seed 1 and 2–4 for seeds 2 and 3. The anchor is excluded from fitting during these updates. Repeated qualification can overfit it.
- Fit the proposal on fresh experience with two Adam passes, retaining up to the 24 largest absolute weight changes. Fit a second proposal from the same holder on fresh experience plus 128 retrieved examples, keeping up to 48 changes. Every method computes both candidates on every step. The two alternatives differ in data, fit order and allowed changes.
- Both trial graphs round-trip through Knotrail without moving the published tip. The joint test requires a positive combined gain, no decline exceeding 0.2 percentage points on either check and a historical score within one point of the starting score or higher. The highest qualifying sum wins. Recent uses only current gain. All methods replay history, including Recent.
- Only accepted players enter the dedicated published history. The live archive has two banks of 512 entries. The anchor, historical repositories, audit logs and frozen exports are separate. The vocabulary and working experience are bounded. Total stored history still grows.

## RETAIN-006, 010 and 012 · Which experiences to keep and retrieve?

Each retrieval reserves 32 random probes before ranking the remaining 96. Loss means that the proposal selects a move with lower teacher visit share than the holder. A full scan after selection measures recall in every run. Only the random probes supply training labels to the admission learner.

| Method | Keep in archive | Retrieve | Rejected / proposal / repair | Losses retrieved | Historical change |
|---|---|---|---:|---:|---:|
| Recent | Uniform | Uniform, current-only gate | 149 / 94 / 117 | 895 / 7,445 (12.02%) | −4.51 pp |
| Uniform | Uniform | Uniform, joint gate | 318 / 23 / 19 | 836 / 6,430 (13.00%) | +2.44 pp |
| Loss | Uniform | Largest measured falls | 318 / 26 / 16 | 7,271 / 7,271 (100%) | +2.36 pp |
| Index | Uniform | Affected terms | 314 / 28 / 18 | 2,195 / 6,890 (31.86%) | +2.70 pp |
| Learned | Half learned | Uniform | 314 / 25 / 21 | 974 / 7,857 (12.40%) | +3.08 pp |
| Both | Half learned | Affected terms | 307 / 32 / 21 | 2,435 / 7,774 (31.32%) | +1.84 pp |

**Index.** At admission, record which terms fire differently for the policy's preferred move and runner-up. For each changed weight, retrieve entries where its direction hurts that stored difference. Sum the adverse changes and rank. This can miss a new competitor, cancellation or a changed preference. It retrieved about 2.45 times the fraction of losses that uniform sampling did, across different evolving populations.

**Learned.** One bank always samples uniformly. In the second, a seven-coefficient logistic model learns admission priorities from subsequent interference on random probes. It uses support, teacher and policy margins, legal move count, fraction of distinguishing terms, ply and an intercept. Losses receive 12 times the weight. A weighted random priority is fixed at admission. This tests predicting vulnerability. Long-term value to future learning remains unmeasured.

**Cached verification.** A second implementation of Loss stores move activation masks and baseline scores, refreshes replaced slots, updates changed columns and recomputes close ties in the original sum order. Its raw masks and scores use 224–296 KiB before overhead. All 368,640 comparisons matched the full scan. All 360 pairs of trial IDs and published tips matched, as did all 18 checkpoint files. These duplicate trials are excluded from the six methods above. Mean selection CPU time was 5.05 ms for full scoring, 2.00 ms cached and 0.44 ms for Index. This includes lazy refresh but excludes the subsequent verification scan, archive admission and training. Load differed between runs. End-to-end speedup remains unmeasured.

## RETAIN-008 and 009 · Qualification and sustained play

[Scores](scores.txt) cover 111 frozen players. Each plays without search against conventional MCTS at 100 simulations per move on all 2,401 four-move sequences in both colours, stream 583211. That is 4,802 games per player and 533,022 total, with a single opponent stream. The first two score columns show different checkpoints. Other counts are means at step 120 across training seeds. Gains and losses count all 2,542 position tasks relative to the initial policy of that seed.

| Method | Points at 100 | Points at 120 | Solved / 742 | Double / 300 | Force / 300 | Gained / lost |
|---|---:|---:|---:|---:|---:|---:|
| Starting policies | — | 40.44% | 503.0 | 120.3 | 110.0 | — |
| Recent | 36.01% | 35.25% | 477.3 | 165.7 | 49.3 | 264.3 / 265.7 |
| Uniform | 39.59% | 39.82% | 490.3 | 145.7 | 93.0 | 164.0 / 140.3 |
| Loss | 38.13% | 39.30% | 494.0 | 142.7 | 91.3 | 154.7 / 138.0 |
| Index | 40.51% | 41.18% | 486.0 | 148.0 | 89.7 | 171.0 / 140.3 |
| Learned | 40.07% | 41.22% | 486.3 | 143.7 | 87.3 | 175.3 / 158.7 |
| Both | 40.90% | 40.82% | 488.7 | 145.7 | 94.3 | 165.3 / 141.0 |

The joint gate reduced turnover sharply. It also accepted far fewer revisions, so a matched acceptance-rate control is needed to distinguish better decisions from slower change. Every method improved mean double-threat creation while losing forced wins. Index reached 32.44%, 38.02% and 53.07% at step 120. The third seed's score does not replicate across seeds. There is no convincing winner between Index and Learned.

The [answer ledger](answers.txt) covers 742 value-preserving decisions and 300 each of win, block, double, prevent, prepare and force. Force requires continuing the winning line against defence. New populations use streams 514832 and 514833 after excluding 651,258 unique roots up to reflection from the six methods, mixed pilot lesson files and previous retention ledger. Filtering applies at the root. The same cases are used at all checkpoints. The sealed test remains closed.

## RETAIN-011 · Early warning

Consider anchor cases where the teacher's favourite move still leads in the holder. A decline greater than 0.01 in its raw policy margin since the previous holder triggered a warning. The next proposal reversed the margin on 880 of 24,389 warned cases (3.61%) and 10,719 of 263,763 others (4.06%). This warning failed to enrich for reversals. Repeated cases and unchanged holders make the observations dependent.

The next qualification test should sample complete self-play continuations, preserve evidence about the outcome after the first decision, and compare against a gate accepting the same number of revisions. Keep tactical labels in the external assessment.

## Reproduce

Run `python3 scripts/rehearsal-audit.py` from the root to reconstruct scores and revision checks from saved records. Each step log includes the two private trial identifiers and the resulting published tip. The first qualifying example per seed includes all 128 retrieved slots and all three policy files.

To regenerate, use the three original mixed pilot repositories and the existing [retention answer ledger](../retention/answers.txt). Use fresh directories to keep the original histories and measurements.

```sh
cargo build --release --bin zero
scripts/retention.sh data 8
WORK=work/rehearsal-new OUT=results/rehearsal-new scripts/rehearsal.sh all
```

The runner also supports separate `train` and `test` stages with the same paths. Evaluation reopens published histories, verifies every exported checkpoint and checks template identity against the starting policy. CPU timings and storage measurements depend on the machine.
