# Foundation 2 • Which corrections deserve a turn?

[Offline replay](Judgement.html) · [Notebook](Judgement.ipynb) · [First registration](PLAN.md) · [Replication registration](REPLICATION.md)

**Cross-fitting did not produce reliable contextual judgement.** At a fixed quota, the initial advantage of pairwise ranking over uniform intervention fell from +0.274 percentage points to +0.020 on new histories and games. Neither experiment passed both uncertainty checks. Keep the six Foundation 1 players frozen.

## What changed between examinations?

The entries are differences in complete-game credit, in percentage points, relative to random selection of the same number of first corrections with identical later gates. Each cell has 512 paired starts. The two crossed cells reuse one axis deliberately.

| Controller training | Initial openings | Fresh openings |
|---|---:|---:|
| Initial six histories | +0.274 | +0.069 |
| New 18 histories | +0.108 | **+0.020** |

The registered initial contrast had 95% intervals [+0.018, +0.530] across opening batches and [−0.243, +0.791] across training histories. Four histories improved. On replication the intervals were [−0.126, +0.166] and [−0.143, +0.183]. Eight histories improved. The two replication panels gave −0.037 and +0.077. No reliable benefit from the ranking method, the use of cross-fitting or separate damage prediction emerged. Neither crossed comparison excludes zero. A signal on one set of openings does not establish training reliability.

## Same first-use budget, same continuation

| Ranking | Initial score | Replication score | Replication wins retained |
|---|---:|---:|---:|
| Always keep A | 50.00% | 50.00% | 100% |
| Uniform without replacement | 49.95% | 49.87% | 92.51% |
| Closest raw score gap | 49.97% | 50.04% | 92.86% |
| Learn incremental value, cross-fitted | 49.88% | 49.90% | 92.61% |
| Separate gain and damage, cross-fitted | 50.20% | 49.85% | 92.61% |
| Pointwise credit, cross-fitted | 50.22% | 49.84% | 92.59% |
| Pairwise ranking, reused | 50.16% | 49.88% | 92.61% |
| Pairwise ranking, cross-fitted | 50.22% | 49.89% | 92.63% |
| Perfect hindsight | 63.50% | 63.66% | 100% |

The confidence control varied from +0.57 to −0.23 pp over random across the replication panels. The replicated ranker's absolute opening interval is [49.65%, 50.13%]. These are offline batch selection measurements. An online player cannot know the future distribution of the batch. Hindsight uses terminal outcomes and cannot be deployed. The incumbent has no interventions.

The replication has 12,288 evaluations per history (512 openings × two seats × twelve correction sources), of which 9,765 offer a correction. The same opening and board may occur under several sources. Each history grants 2,461 first interventions. Methods receive the same quota within each source and each 16-opening batch, rounding 25% to the nearest integer, halves up, averaging uniformly over ties. The realised fraction is 25.20% of offers. All no-proposal cases remain in the competitive denominator. Seats, sources and histories are averaged before a paired t interval across 32 batches. The second interval uses paired differences across controller histories on those fixed openings. Neither is a joint two-way interval. These are conditional on common upstream players.

### Does the ranker rescue mistakes?

Averaged across 18 fits, granting the first correction with learned later permissions improved 458.1 outcomes, harmed 472.5 and left 1,530.4 unchanged. The ranker retained **24.96%** of helpful changes and prevented **75.15%** of damaging changes. Uniform selection retained 25.20% and prevented 74.81%. Credit assigns a half point to a draw, so counting signs alone cannot reconstruct the score.

Of 5,976 incumbent wins, the ranker lost 440.4 and acquired 434.3 from previous draws or losses. Among 1,249 interventions on prior nonwins, 34.77% became wins, versus 34.57% for random. The ranker's later corrections helped 171.8 and harmed 158.8 compared with granting just the first. With all later grants withdrawn the primary contrast was +0.061 pp [−0.097, +0.219] over batches. The initial 10% and 50% sensitivity comparisons were +0.19 and +0.25 pp. These are secondary measurements. No solver or perfect-play claim.

## A draw, a loss and a win on the same board

Open the replay and scroll to **Same correction, different future**. Replication opening 15 (zero-based index 14), source 4, Black at ply 20. Keeping B3 ends permissions and draws 32–32. Force E7, then follow history 6 and lose 13–51. Force E7 and follow history 23 to win 34–30. These two paths agree for six plies from this decision. Only one of 18 continuations won and 17 lost. All 19 paths, including the incumbent, matched an independent live policy driver. The first intervention was forced for this diagnostic. The ranker did not discover the winning path. The viewer's four rank examples are a separate selection of illustrative outcomes.

[Exploratory hindsight analysis](results/hindsight.json) picked the first case with opposite signed effects across histories. The consequence varied on 5,117 of 9,765 offers, with 142 strictly opposite signs. A sign reversal requires the same incumbent draw since wins and losses sit at the ends of the credit scale. Holding the first selection identical across all 18 histories but allowing hindsight about mean consequences gives 62.58%, only 1.07 pp below the per-history oracle. Ranking in hindsight by single-use outcomes then allowing the actual suffix gives 60.81%. So continuation dependence is real but cannot explain most of the available opportunity here.

Even an oracle restricted to equal treatment of identical four-bit observations within each source and batch, shared across histories, reaches 53.06%. Granting by the full observation reaches 62.58% under that same hindsight rule. These are optimistic, batch-specific sorts by mean realised credit within an observation. They do not prove a fixed mapping can transfer. Continuous fields can distinguish cases without predicting their outcomes.

## Mechanisms and costs

* With both colours against frozen Direct A (VALUE fit 1), a first correction replaces the proposed move, then the depth-eight cross-fitted Ancestry gates 2–8 decide later offers. Declining ends further interventions. All methods for a history share those exact gates. Terminal game credit comes from paired complete continuations. No outcome appears in input features. All upstream correction sources were frozen before this study.
* Six original fits use the previous Ancestry panels and gates. Eighteen fresh fits use new openings disjoint by symmetry from prior panels and archived exclusions. Within each history the 16 teaching pairs are split into two halves balanced by opening length. The cross-fitted label for each row follows a producer fitted exclusively on the other half, including all its label ancestors. Reuse follows the assembled deployment gates on the same 16 pairs. Label producer, actual suffix, authority scope, observation groups and examination receipts remain separately inspectable. The independent 16- and 112-pair controls use unexposed blocks in addition to the original suffix, for 32 and 128 lifetime pairs respectively. They scored 50.04% and 50.09% with pairwise ranking on the original exam. Earlier source acquisition is common and outside these costs.
* The research Learn worker pinned in foundation/control/paired.py selected continuation projections and supplied the incremental comparator. We ranked by mean available estimate across equally selected projections, using zero if missing. This converts its estimates to a fixed quota, overriding its usual abstention. It has four binary fields. Corresponding four-bit pairwise control scored 49.87% then 49.89%. Other linear models also receive scaled empties, gap, threshold distance and counts of empty, friendly, opposing and off-board neighbours around both moves. Those extra observations confound direct comparisons with Learn.
* Zero supplies the game, permission design, input fields and experimental objectives. The pairwise linear model compares each offer with two sampled offers from different openings of the same source. It learns which outcome change is greater, with ties at half. The pointwise model predicts scaled credit. Separate heads predict positive and negative credit magnitude and subtract. All use 64 full gradient steps from zero, step 0.5 and L2 gradient 0.05 times weights. No neural player or lexical code was imported. QLM informed the diagnostics, Learn confirmed the worker's scope. This tests a shared experimental principle.
* Initial 16-pair reuse and cross-fitted heads each see 306 offers on average. Cross-fitted ranking uses about 612 pair rows per step, split heads two outputs per offer and pointwise one. Mean fit CPU times were 2.79, 3.01 and 2.49 ms respectively, excluding row and pair construction. Learn fit, cold reopen and probes took 96 ms including process overhead. These are different jobs and computational budgets. The fresh upstream chain costs 22 Learn gate fits per history including shadow producers and the reference first gate, averaging 1.93 CPU s. The matched design fixes evidence, ranking capacity for reuse vs cross, first permissions and possible subsequent work. Realised later uses vary. No deployment latency claim.

## Reproduce

Use Python 3.12, NumPy 2.4.2 and rustc from the Foundation checkout. The notebook only needs Python and adjacent results. The viewer runs offline. Offline checks replay the terminal games, rebuild first-use decisions and independently sort primary scores and boundary ties. From the repository root run the following on a disposable copy.

```sh
D=foundation/judgement
python3 "$D/verify.py" --offline
python3 "$D/check_replica.py" --offline
python3 "$D/witness.py" --offline
python3 "$D/hindsight.py"
python3 "$D/show.py"
```

Full refits additionally require the pinned research Learn executable (LEARN_AUTHORITY), previous Ancestry native generator, original exclusion identities and native VALUE binaries. Use a clean work/judgement directory and preserve the original results elsewhere for comparison. In the prepared local workspace run guarded.py with stages fit, panels, evaluate, verify, new_fits, replicate and check_replica in order. The supervisor checks system pressure, limits retries and resumes hashed 16-opening blocks and individual upstream fits. CPU records vary by run. Run witness.py without --offline to drive the live policies. The initial panel command stopped on an import collision before generating any games. The explicit module path fixed it without changing the frozen hashes. The notebook uses tolerance for floating-point sums of fractional boundary ties.

[Initial](results/report.json) · [Replication](results/replica.json) · [Opening swap](results/new_openings.json) · [History swap](results/new_histories.json) · [Separate competition snapshot](results/clock.txt)

The independent Rust checker replayed 45,748 distinct initial terminal paths and 71,858 distinct fresh training and examination paths. Scalar checks cover 1,536 batch-history combinations across all four comparisons. All 396 fresh gate records reopened, and refitting reproduced the pinned models. Chromium tested the viewer offline at 1440×900 and 390×844. No deployment, change to the research worker or promotion.

**Next test.** Before adding more ranking layers, ask whether new pre-decision observations can predict paired consequences across disjoint opening families. Compare coarse and expanded observations with a common learner and budget. Keep the actual deployed suffix pinned and qualify it on fresh games. For Learn, preserve the label-generating ancestors, execution dependencies, quota/tie policy, independent evaluation groups and subsequent authority separately.
