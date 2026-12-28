# Can Zero improve while it sleeps?

**A single offline session sometimes helped. No sleep schedule showed sustained accumulation.** A more promising result came from asking which decision broke a previously guaranteed win. On fresh positions the private repair changed the total from 25 to 41 guaranteed wins. All three seeds gained guarantees, though one lost playing strength.

[Try three defences in the offline viewer](case.html) · [Protocol and follow-ups](protocol.md) · [Audit the records](../../scripts/consolidate-audit.py)

These are Connect Four continuations from three independently trained mixed-start generation 15 minds. Here step 100 means another 100 joint policy and value revisions. The earlier [policy-only study](../strategy/README.md) used different training, opponents' random streams and exam populations. Its 63 starting guarantees and 45.29% moving average are historical context. We started each comparison again on the same positions and match stream within that comparison.

## What happened during a single sleep?

For S4 at step 100, the fast player had finished all its games and searches. The published player still reflected step 95. We folded in the five fast snapshots in order, then fitted five saved batches of 64 decisions, with no new searches or games between measurements. Matches were played afterwards against the frozen snapshots. Three extra randomness streams each used all 2,401 four-move sequences in both colours, a total of 43,218 games per stage across the three training seeds.

| Frozen S4 player | Direct score against MCTS 100, repeats | Seed 1 | Seed 2 | Seed 3 | Guaranteed wins on the main exam |
|---|---:|---:|---:|---:|---:|
| Before sleep | 37.91% | 24.99% | 40.11% | 48.64% | 46 |
| After averaging | 37.95% | 25.26% | 40.00% | 48.60% | 47 |
| After replay | 38.29% | 26.49% | 39.90% | 48.47% | 41 |

The mean gain was 0.37 percentage points before rounding. Replay contributed 0.33 points after averaging. Seed 1 drove the gain. The player lost ten guarantees and gained five. On the first match stream, all three seeds improved and the mean gain was 0.93 points. The repeats show why one stream can mislead.

| Offline schedule | Pre to post score change at 100, repeated streams | Seeds up | Guarantees lost / gained during session |
|---|---:|---:|---:|
| S3 every generation | +0.67 pp | 2 | 9 / 3 |
| S4 every fifth | +0.37 pp | 1 | 10 / 5 |
| S5 on interference | −0.10 pp | 0 | 11 / 5 |
| S6 counterfactual | −0.07 pp | 1 | 6 / 6 |
| S7 adaptive duration | −0.14 pp | 1 | 8 / 6 |

The S4 session at step 500 gained 0.19 points on repeats, again in only one seed, and gained eight guarantees while losing four. These are snapshots at block ends. They cannot estimate an average over all nights. S5 and S7 also have a mandatory block-end flush.

## How the full schedules compared

The two continuous baselines share one exact training path. C1/S1 uses the fast player. C2/S2 uses its passive 1% moving average. C3–6 introduce the slow player into training. S3–7 allocate part of the fitting budget to the slow player instead. S3 and S4 isolate how often the same wake data are consolidated. S3 and S6 compare ordinary and counterfactual auxiliary experience. The C2 to S3 comparison changes both the recipient of replay and subsequent fast experience.

**Step 100, first qualification stream.** Scores are means over three training seeds. Direct uses no search against conventional rollout MCTS 100. Guided gives both players 100 simulations. Timed gives each guided or conventional search a target of 300 microseconds of thread CPU per move. The last four columns compare strategy sets with the start, one point for each seed and position. The 300 positions are shared, so 900 checks do not represent 900 independent positions.

| Player | Direct | Guided | Timed | Kept | Lost | New | Total (net) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Start | 40.26% | 81.22% | 64.00% | 50 | 0 | 0 | 50 |
| C1 / S1 continuous | 39.80% | 83.56% | 62.42% | 26 | 24 | 15 | 41 (−9) |
| C2 / S2 moving average | **41.50%** | 82.83% | 65.17% | 35 | 15 | 12 | 47 (−3) |
| C3 slow self-play | 41.21% | 83.00% | 63.92% | 44 | 6 | 8 | 52 (+2) |
| C4 fast versus slow | 41.26% | 83.44% | 64.50% | 39 | 11 | 11 | 50 (0) |
| C5 mixed opponents | 41.07% | 82.39% | 63.83% | 40 | 10 | 9 | 49 (−1) |
| C6 slow policy guides fast value | 40.95% | **84.28%** | **66.08%** | 45 | 5 | 9 | **54 (+4)** |
| S3 every generation | 38.59% | 78.89% | 59.58% | 24 | 26 | 16 | 40 (−10) |
| S4 every fifth | 38.71% | 79.17% | 61.58% | 24 | 26 | 17 | 41 (−9) |
| S5 on interference | 38.67% | 79.39% | 60.17% | 24 | 26 | 16 | 40 (−10) |
| S6 counterfactual | 37.29% | 81.11% | 61.50% | 24 | 26 | 17 | 41 (−9) |
| S7 adaptive duration | 38.86% | 80.67% | 61.67% | 24 | 26 | 17 | 41 (−9) |

The repeat scores for S3 and S4 were 38.25% and 38.29%. Little separates the schedules. S6 generated 1,193 branches from losing decisions and scored 37.21%. At step 100 the passive average scored 41.33% on repeats, up from 40.07% at the start, with gains in each seed. C6 scored 40.59%. Its 45 retained guarantees and nine additions warrant attention. Solved accuracy alone would miss this result. Both C6 and the starting player scored 69.72% on the separate 742-position exam.

### What survived to step 500?

We selected C6 and S4 at step 100 with a [separate match screen](screen.txt) before generating tactical labels. Their leads over the next candidate in their respective groups were just 2 and 1.5 game points out of 3,000. The first 100 steps were regenerated on extension. All four saved snapshots every 25 steps matched byte for byte. No additional training seeds entered the extension.

| Player | Direct at 100 / 300 / 500, first stream | Repeated direct at 500 | Guided / timed at 500 | Kept / lost / new at 500 | Total at 100 / 300 / 500 |
|---|---|---:|---|---|---|
| C1 | 39.80 / 36.19 / 35.19% | 35.50% | 78.22 / 62.42% | 17 / 33 / 17 | 41 / 24 / 34 |
| C2 | 41.50 / 38.92 / 36.91% | 36.97% | 81.50 / 62.75% | 17 / 33 / 9 | 47 / 34 / 26 |
| C6 | 40.95 / 40.32 / 38.92% | 38.39% | 84.61 / 63.83% | 21 / 29 / 13 | 54 / 42 / 34 |
| S4 | 38.71 / 38.47 / 37.02% | 36.09% | 82.78 / 65.33% | 15 / 35 / 17 | 41 / 48 / 32 |

In an unmodified 1% EMA, the initial coefficient falls from 36.60% at step 100 to 0.66% at 500. Offline refitting changes that interpretation for S3–7. All four extended players finished below their starting direct score and guarantee count. The guided C6 score held up better. A stronger teacher, changing experience, a larger wake budget or other schedules could change this outcome.

## A separate sleep experiment using defensive counterexamples

We reopened the S4 step 100 repository for each seed. Each proposal was a private Knotrail trial. The published tip stayed fixed. Only historical self-play positions entered the following procedure.

1. Find positions on which the starting direct policy beat every legal defence within 1,024 calls, excluding single-move proofs. Deduplicate reflections and alternate roots between a rehearsal pool and an internal check.
2. For each lost guarantee, run the new direct player until a legal defence draws or wins. Walk the witness until the old and current players first choose differently. That is a candidate place to investigate. A different choice can still be winning.
3. Compare 320 fresh searches per method, 64 simulations each, from uniform historical guarantee roots, refuted roots, or the first divergent positions. The frozen current player supplies visits and values. There is no instruction to play the old move. Fit five batches in private. This experiment uses new internal search and no external games during repair.
4. Exclude matching rehearsal roots and divergence states from the internal check. After freezing the proposals, generate another 300 independent open forced-win roots excluding recorded training inputs, earlier exams and the historical witness lines. No sealed population was opened.

| Proposal | Repaired on other historical roots / 166 | Broke / 759 | New exam wins by seed | Fresh total | Lost / added vs unchanged | Direct score on transfer stream |
|---|---:|---:|---|---:|---:|---:|
| Unchanged | 0 | 0 | 7, 2, 16 | 25 | 0 / 0 | 38.27% |
| Uniform old wins | 41 | 37 | 5, 4, 20 | 29 | 4 / 8 | 37.09% |
| Refuted roots | 59 | 54 | 10, 4, 24 | 38 | 2 / 15 | 36.14% |
| First divergent decision | **89** | 61 | 15, 3, 23 | **41** | 2 / 18 | **38.81%** |

The initial player guaranteed 47 wins on this second population. The divergence repair kept 28 of those and gained 13 others. The 18 additions relative to the unrepaired player include both recoveries and new wins. Seed 2 lost 38 historical guarantees while repairing 19, and its transfer match score fell from 40.27% to 37.60%. On a separate match stream used for the internal check the mean scores were virtually identical, 38.36% unchanged and 38.35% repaired. There is evidence for transferring some repairs to other strategies. A general strength gain remains unconfirmed. The next useful control is a paired choice between the first divergent decision and another decision on the same refutation, with a check on collateral losses before publication.

## Budgets and implementation

* Each generation spends 128 decisions × 64 simulations, 96 main and 32 auxiliary. The fast joint fit uses 96 new and 32 historical examples. A second fit uses 32 auxiliary and 32 historical examples, routed to fast or slow. Sample the last eight main batches with replacement, initialising with the first batch. Each fit requests two passes per function. The standard value fitter may retry at a lower rate. Completed games mix terminal return and best search mean equally. Truncated games use search means. S6 replaces auxiliary starts with a different nonterminal legal action after a historical loss, falling back to ordinary starts when necessary.
* C4 alternates starting sides. C5 cycles ordered matchups with one of four archived fast snapshots, updated every 25 steps. S5 triggers on fewer agreements with search's most visited move across 32 replay examples following the main update. S7 takes up to two waiting batches per such trigger. All pending work is spent by each five-step deadline. S5 and S7 averaged 47.3 sessions in 100 steps. This is a simple heuristic, with no biological claim.
* Every ten steps, fast can grow two policy templates and one value template. Fast retains at most 24 and 12 above initial counts. [Mind::consolidate](../../src/mind.rs) aligns templates separately within each function, admitting new ones from zero, decaying absent ones towards zero, and keeping first birth on return. A changed definition is a new identity. This measures distinct structural discovery. It does not prove each new computation useful.
* Mean policy plus value counts grew from 326.3 to 356.3 at step 100 and 473.7 in C6 and S4 at step 500. Fast is capped, the slow union is not. S4 mean text size grew from 21,668 to 30,533 bytes and mean direct CPU from 2.03 to 2.61 microseconds per move. C2, C6 and S4 averaged 96.23, 97.05 and 64.39 MB of published segments by step 500. Their main training threads took 33.70, 33.84 and 25.04 CPU seconds on average. The matched budgets are search decisions and fitting examples. Actual costs differ, including fewer graph publications for S4. Segment bytes exclude file overhead, private memory and snapshot exports. Main-thread time excludes child threads, setup and qualification.
* Each training candidate is checked after a private graph round trip and checked again at publication. The slow player publishes at the scheduled boundary. There is no tactical veto. The [verifier](../../src/strategy.rs) checks the deterministic policy against every legal reply, stopping at a witness or five million calls. All 106,200 main and 5,400 transfer checks resolved. A refutation disproves the guarantee from that position. It need not imply that no winning strategy exists.
* Qualification uses points with draws worth half. Full direct scores use all four-move openings in both colours. Intermediate steps use 500 pairs. Guided and timed scores use 150 and 100 pairs per seed. Actual mean timed move costs were 305.07 and 308.23 microseconds, including search construction and disposal. Equal-time results vary with hardware and timing. Repeating opponent streams tests randomness on the same openings. Three training seeds and small guarantee sets limit inference.
* The main exam excluded 1,740,547 canonical keys before sampling. Exclusion covers recorded training positions and reflections, not every internal MCTS node or descendant of a proof. The 742 solved and 300 forced-win roots are generated separately. The original and transfer populations have different starting counts. Do not subtract scores across populations.

## Reproduce

Run `python3 scripts/consolidate-audit.py` to check the saved ledgers, replay losing witnesses and reconstruct the tables. Open [case.html](case.html) locally for three selected recovery examples. It scores legal actions directly from exported terms and verifies all replies in the browser. It is a standalone research viewer. The native Arena app is unchanged.

For a complete rerun with local mixed-start pilot repositories, the retention lesson and long-board exports, future streams and previous open exam records present, use `WORK=work/consolidate-new OUT=results/consolidate-new bash scripts/consolidate.sh`. This uses several GB of scratch storage. The [training code](../../src/bin/zero/retain/consolidate/mod.rs) and [qualification code](../../src/bin/zero/retain/consolidate/qualify.rs) run separately. The per-run files record scheduling, cost and revision IDs. [Matches](matches.txt), [repeats](repeat.txt), [guided play](guided.txt), [accuracy](accuracy.txt), [roots](roots.txt), [proofs](proof.txt), [repair](repair.txt) and [transfer proofs](transfer-proof.txt) preserve the individual observations.
