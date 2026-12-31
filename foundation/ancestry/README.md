# Foundation 2 • Who taught the teacher?

[Offline demonstration](Ancestry.html) · [Executable notebook](Ancestry.ipynb) · [Registered comparison](PLAN.md) · [Complete results](results/summary.json)

**Reusing a continuation's teaching games made it look increasingly valuable.** At eight stages the same frozen programmes suggested a gain of 7.79 percentage points on teaching games, a loss of 0.23 on subsequent screening games and a loss of 0.66 on the final examination. The narrower hypothesis about indirect exposure alone remains open. No new player qualified.

## What was measured

A correction replaces Foundation 1 Direct's move with its alternative. A gate decides whether that correction may proceed. Refusal ends all further corrections. We fitted separate chains with limits of 1, 2, 4 and 8, working backwards. Each gate learns the difference in terminal game credit between granting and following the learned continuation, and stopping now. We generate later opportunities assuming earlier grants. At deployment only reachable gates run.

Zero supplied the 12 frozen Othello correction sources from Permissions, opponent A (VALUE fit 1), legal play, paired score, 16–40 empty window, ordering and four binary tests (empties, score gap, previous vote and distance from its threshold). Learn's pinned experimental authority worker chose among 11 subsets of up to two fields by summed held-opening gain, preferring fewer fields on ties. Every tied projection must support a positive gain. Zero compiled all 16 decisions, recorded which programmes generated each teaching label, and tracked which programmes would execute. The worker alone cannot exclude indirect exposure. No search or exact solver informs the gate at play time.

Six independently sampled controller histories share the same frozen upstream programmes. Each opening contributes both colours and every source, including inactive ones. One draw counts half. The 768 training pairs, 192 subsequent screening pairs and two 128-pair fresh examinations have distinct roots under symmetry. These are 8- or 16-ply random legal starts. Exposure is measured for these controller histories by opening, including neutral observations. We cannot exclude all shared later positions, prefixes or dependencies of the older frozen players.

**First-use estimate.** Wherever offered, force the first correction, then follow the learned suffix. Compare with rejecting immediately. Include zeros for no proposal. Optimism is estimated minus realised incremental credit in percentage points. This isolates the evidence for giving permission before letting the first gate select its own examples.

| Evidence rule | Depth 1 | 2 | 4 | 8 | Estimated at 8 | Realised at 8 | Mean absolute error at 8 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Same 16 pairs throughout | −0.97 | +4.44 | +7.01 | +8.46 | +7.79 | −0.66 | 8.46 |
| Direct, two alternating blocks | −0.97 | +0.97 | +2.25 | +2.26 | +2.19 | −0.07 | 3.87 |
| Ancestral, new block per step | −0.97 | +0.97 | +0.36 | +0.49 | +0.30 | −0.18 | 1.93 |
| Cross-fitted, two halves | −0.97 | +0.86 | +0.42 | −0.11 | +0.52 | +0.63 | 3.20 |
| Prospective, new 32-pair screen | −0.41 | +1.62 | +0.77 | +0.44 | −0.23 | −0.66 | 1.61 |

Direct and ancestral are identical at 1 and 2. At 8, the direct check found zero immediate overlaps, yet all 16 first-gate groups appeared deeper in each teaching ancestry. Full separation had zero. The registered direct minus ancestral contrast was **+1.77 pp** (paired 95% t interval −1.70 to +5.25 over six histories, conditional on examination openings). Both panels were positive (+1.89, +1.65), but the interval failed the criterion. History differences were +1.65, 0, +0.15, +1.31, +8.28 and −0.76. Keeping the direct continuation fixed and replacing the teaching panel with untouched block 2 changed the estimate by only +0.20 pp on average (teaching minus untouched). Distinct evidence counts and changes to the fitted continuations also matter.

[Secondary comparisons](results/calibration.json) are exploratory, with no correction for multiple testing. Reuse optimism rose from depth 1 to 8 in all six histories, mean +9.42 pp [6.07, 12.77]. The prospective screen cut the depth-eight estimate by 8.02 pp [5.38, 10.66] on the identical frozen programmes. This comparison changes evidence alone. Screening a programme and measuring its success after selection require separate samples.

Cross-fitting generated each label with a continuation trained solely on the opposite half, then fitted deployed gates on all out-of-fold rows. Replaying the assembled continuation on those same teaching groups raised the estimate by 4.51 pp [1.97, 7.06], positive in all six histories. The label producer and deployed chain must be identifiable separately. Low average bias can hide large errors per history. Even cross-fitting had +3.32 pp optimism when scoring the entire gated player on its fitting evidence.

## Actual play with up to eight corrections

| Method | Score vs A, 95% | First grant | Prior wins retained | Wins gained / lost | Random score at same rate | Reached 8 |
|---|---:|---:|---:|---:|---:|---:|
| Reused | 49.47 [48.51, 50.44] | 74.30% | 69.70% | 5,389 / 5,367 | 49.35 | 1,749 |
| Direct | 49.47 [48.59, 50.35] | 47.33% | 80.17% | 3,450 / 3,513 | 49.72 | 4 |
| Ancestral | 49.53 [48.75, 50.32] | 37.36% | 84.74% | 2,651 / 2,703 | 49.87 | 2 |
| Cross-fitted | 49.87 [49.09, 50.65] | 37.75% | 84.80% | 2,757 / 2,693 | 50.04 | 48 |
| Prospective | 49.89 [49.35, 50.44] | 35.09% | 85.87% | 2,562 / 2,503 | 49.79 | 12 |

A against itself scores 50% by colour reversal. Counts are transitions of actual wins against A across 36,864 evaluations per method, including repeated use of the same openings. Draws affect score. No perfect-play guarantees. Paired normal intervals average histories, sources and seats within each of 256 openings, conditional on the fits. No claim of replication across independently retrained source players. Actual depth is often much smaller than allowed depth. Prospective uses the reused candidate for estimation before screening, then reverts to A unless private **whole-game** improvement is strictly positive. Admissions were 4, 4, 4 and 3 out of six respectively.

[Rate controls](results/matched.json) use analytic expectations within each history and source. Randomly granting the same number among eligible games keeps the suffix fixed. Thinning actual first grants to the lower count for direct and ancestral (zeros included) gives 33.38% each, scores 49.65 and 49.52, and retention 86.12% and 86.24%. The raw 4.57 pp retention difference shrinks to 0.12. The stricter supplementary five-way minimum including inactive strata leaves just 5.86% grants and scores from 49.91 to 50.00. These checks control first use only. The registered smallest-positive comparison excludes inactive rows from that minimum and therefore cannot equalise unconditional rates. It remains in summary.json. No evidence here warrants preferring learned selection to matched random intervention.

## Acquisition cost

Per depth-eight programme, averaged across histories, counting upstream label variants once per programme. These are standalone logical costs even when the same nodes were cached across arms.

| Method | Lifetime pairs | Learn fits | Teaching rows | CPU s | Raw Core MB |
|---|---:|---:|---:|---:|---:|
| Reused | 16 | 8 | 1,769 | 0.79 | 1.74 |
| Direct | 32 | 8 | 1,764 | 0.78 | 1.73 |
| Ancestral | 128 | 8 | 1,753 | 0.76 | 1.73 |
| Cross-fitted | 16 | 22 | 3,231 | 2.01 | 3.56 |
| Prospective | 48 | 8 | 1,769 | 0.79 | 1.74 |

CPU includes fitting, reopening, 16 probes and compression. Lifetime pairs include private screening and exclude common exams and earlier source acquisition. Screening replay and game generation are outside fit timings. Cross-fitting saved distinct openings versus ancestry at about 2.6× fitting CPU. No established gain in playing strength per unit cost. Monitored successful tasks used 144.63 CPU s for teaching generation and setup, 51.74 for acquisition, 30.40 for screening, 16.41 for assessment replay and 47.23 for verification. These include monitoring and exclude auxiliary work and two stopped assessment attempts including initial exam generation. A parity assertion caught a factor-of-two conversion error after generation. The margin was already in game credit, so converting to points requires multiplying by 100. We corrected the calculation and reused the verified cache without changing any fit, qualification, seed or hypothesis.

## Replay and next test

Run Ancestry.ipynb from this directory or the repository root using Python 3.12. Open Ancestry.html locally and use the arrows to follow the evidence. In direct mode the first gate has 16 overlaps visible only through its descendants. Switch to ancestral or inspect the separate teachers for cross-fitting. This is recorded replay. Chromium checks passed at 1440×900 and 390×844.

From the Foundation checkout with Python and rustc, the independent reconstruction needs no experimental worker. It validates teaching rows, ancestry, every projection score and compiled decision, both examinations and all 108,086 distinct terminal trajectories (188,960 records). Use a disposable copy for regeneration.

```sh
D=foundation/ancestry
python3 "$D/check_ancestry.py" --offline
for name in calibration matched detail view; do python3 "$D/$name.py"; done
```

Full local replay uses the separate private recovery assets. Run `bash foundation/ancestry/restore.sh /path/to/recovery-directory` from a fresh checkout at the same revision with no previous work folders. It verifies local checksums, reconstructs all 1,216 starts using the saved exclusion set, and checks 444 restored records and 384 live games. The native research Learn binary is platform-specific. It is excluded from Git. To refit from recorded games in a disposable copy set LEARN_AUTHORITY to the restored authority executable, then run acquisition.py, prospect.py and examine.py in sequence using the restored native branch generator or the original workspace. For a full new run in the original prepared lab use `python3 foundation/ancestry/guarded.py origins acquisition prospect examine check_ancestry`. This needs the earlier private exclusion inputs and native files. Model scopes exclude timings, but record hashes including CPU times can differ on refit.

For Learn, retain direct groups and the full ancestry of label producers per fold, separately from execution dependencies. Pin the policy, continuation and screening evidence. Invalidate qualification when these change. For QLM the analogous group should include all related observations from one story. Test with the producer frozen and then with independent source fits. Neither transfer nor improved contextual judgement has been established.

No competitor, website or shared API changed. The [ARENA snapshot](results/clock.txt) is a separate progress count.
