# Zero XIV · Judging an unfamiliar computation

**The judge learned to rank changes proposed by relationships it had never been taught to judge.** On nine later additions, its ranking beat uniform choice at the same intervention count on both fresh panels for every term. No individual addition passed the repeated competitive and preservation test. The strongest follow-up finding concerns how the judges divide a limited number of changes among different proposals.

[Offline experiment](Unseen.html) · [Executable notebook](Unseen.ipynb) · [Reproduction](REPRODUCE.md) · [Primary protocol](protocol.md) · [Single-term replication](replication.md) · [Allocation replication](allocation.md)

Open the offline experiment, choose A or B, then open the second experiment and switch **Allocate** from XIV to XIII. Leave **Choose** on XIV. The number of interventions stays fixed.

## What transferred?

The Zero XIII judge learned from 2,304 disagreements involving one Connect Four term. Zero XIV saw 4,608 disagreements across 18 term interventions from three other archived histories. Both use the same 38 supplied observations of two candidate moves and their competing contributions. No new templates, tactical rules, term identity inputs, or inference search were introduced. Training used paired autonomous continuations. Exact values served only for independent assessment.

For XIV the training players were ROUTE histories 1, 2 and 3. Evaluation used 101, 102 and 103. The unlabelled screen selected terms that frequently displaced the incumbent move. It excluded syntactic duplicates under reflection across the training vocabularies and test interventions. The primary intervention appends a later step-400 early term at its archived weight to that history's earlier step-100 reference, where it was absent. The pair is constructed experimentally. The reference did not necessarily acquire the individual term through this sequence. Restoration tests switch a term in an existing dictionary off and on.

## Primary result · same number of changes

Each term has two panels of 256 independent six-empty disagreements. Choose the 128 highest-ranked changes per panel per term. The contrast is the gain over expected uniform selection of 128, in game points per 100 disagreements. Values assume perfect play after the first action. The brackets are conditional paired bootstrap 95% intervals.

| Test | Terms | Panel A | Panel B | Terms positive A / B |
|---|---:|---:|---:|---:|
| Later additions | 9 | +5.49 [4.24, 6.52] | +4.28 [3.06, 5.49] | 9 / 9 |
| Existing term restorations | 18 | +4.26 [3.36, 5.00] | +4.65 [3.69, 5.31] | 17 / 18 |

The three history means for later additions were +4.49, +5.21, +6.77 on A and +3.55, +4.69, +4.59 on B. Both panels met the preregistered criterion. These are positive point estimates for each term, not claims of individual statistical significance. Panels repeat fixed relationships on new positions. There are three held-out histories.

A judge using only the 16 local occupancy differences obtained +4.93 and +4.71 on later additions. The first 22 score, phase and rank inputs alone gave −0.13 and +1.63. Removing the local probes hurt ranking on both panels. The complete judge had no established advantage over local observations alone. The three separate full fits produced +5.95, +3.49 and +3.06 on A and +4.84, +2.24 and +2.93 on B.

## Does it help in a game?

The executable judge accepts a proposal when its mean estimate is positive. Across 4,608 disagreements on the nine additions it accepted 2,674. It kept **757/1,065 beneficial changes** and prevented **623/1,078 harmful ones**. Its +263.5 game points relative to staying with the incumbent compare with +52.20 expected for uniform changes at its per-term, per-panel counts. Always switching cost 28 points. Four deterministic half-rate suppression controls changed 2,264–2,339 choices, with net changes between −43.5 and −1. Their realised rates differ.

The additional ordinary endgames and paired starts below are distinct from those disagreement samples. The nine additions displaced the leader on only 253/18,432 ordinary roots. Full guarantees test a fixed policy against every legal defence. Scores compare against the corresponding term-off incumbent on 9,216 paired starts, both seats. Pooled entries describe separate interventions across distinct roots.

| Later additions, A and B | Guarantees gained | Lost | Net | Score and paired 95% interval |
|---|---:|---:|---:|---:|
| Full | 74 | 58 | +16 | 50.14% [49.92, 50.37] |
| Half weight | 38 | 26 | +12 | 50.22% [50.05, 50.39] |
| Local judge | 60 | 28 | +32 | 50.10% [49.91, 50.29] |
| XIV full judge | 49 | 24 | +25 | 50.07% [49.88, 50.26] |
| XIV unanimous | 19 | 4 | +15 | 50.11% [50.00, 50.21] |
| XIII single-term judge | 28 | 5 | +23 | 50.01% [49.86, 50.16] |

XIV retained 7,628/7,652 guarantees. Net gain was +0.136 percentage points of ordinary positions [0.045, 0.227]. The loss rate was inside 0.5% in aggregate, with no demonstrated head-to-head improvement. Half weight had a positive pooled score interval but no individual addition replicated the complete criterion. The 18 restorations under XIV gained 464 and lost 282 guarantees across 36,864 roots. Score was 50.10% [49.88, 50.31] on 18,432 paired starts. Only one restoration met the controlled criterion on A, and none on B. There is no basis to promote a player.

## An older judge did better

XIII ranked the original nine additions at +6.18 and +6.68 on the same quota. It had previously seen another player from history 101. We therefore registered a fresh comparison on six other later additions from 102 and 103, absent from the six starting dictionaries. No threshold or model changed.

On **3,072 new disagreements**, XIII led XIV by **2.73 points per 100** at half acceptance [1.71, 3.87]. It led on five of six terms and in both history means (+2.67 and +2.80). XIII ranked +5.57 over uniform and XIV +2.84. Both still lost points against declining everything at this quota.

| Frozen threshold | Accepted | Benefits kept | Harms prevented | Net first-action points |
|---|---:|---:|---:|---:|
| XIII | 467 | 186/566 | 970/1,029 | +115 |
| XIV | 2,035 | 436/566 | 412/1,029 | −175 |

These are different terms with a less favourable mix of changes. The same judge can rank above random and accept far too many proposals. The offline deck includes all 814 cases where these judges chose actions with unequal exact values. XIII chose the better action 561 times, XIV 253. The selected deck is unsuitable for estimating ordinary playing strength.

On 24,576 additional ordinary roots XIII gained 10 and lost 3, while XIV gained 20 and lost 14. Across 12,288 paired starts the score difference XIII minus XIV was +0.020 pp [−0.050, +0.091]. Superiority in complete games remains unestablished. Source histories, amount of teaching, term distributions and continuation outcomes differ. This comparison cannot isolate training diversity.

## Where should Zero spend its interventions?

In an exploratory exchange, XIV choosing its own top 467 changes across all six terms lost 66.5 points. Keeping XIV's same ordering within each term but giving it XIII's six separate counts gained 99 points. That motivated a new registration and **two fresh position replications** with the same terms.

Each panel contains 256 disagreements per term. Allow exactly 256 switches total across 1,536 cases. One judge allocates counts to terms according to how often each term appears in its global top 256. The other judge chooses positions within each term up to those counts. The entries are net first-move game points relative to declining every change.

| Allocates switches | Chooses positions | A | B |
|---|---|---:|---:|
| XIV | XIV | −26 | −47 |
| XIII | XIV | **+63** | **+41** |
| XIV | XIII | +14 | −3.5 |
| XIII | XIII | +87 | +73.5 |
| Equal across terms in expectation | XIV | +1 | −22.67 |
| Uniform over positions in expectation | Random | −35.08 | −33.92 |

With XIV still choosing positions, changing only the source of the counts improved value by **+5.79 points per 100 [4.20, 7.13]** and **+5.73 [3.94, 6.84]**. For example, panel A assigned 96 changes to 102-add-347 and 31 to 103-add-293 under XIV. XIII allocated 11 and 108 respectively. The controls repeat the choice and allocation inside each bootstrap draw.

This separates two measurable abilities, ordering individual cases within a term and comparing estimates across terms. The intervention changes the mix of selected actions without changing the within-term order. It does not explain why the estimates differ. The batch uses equal disagreement counts per term, an artificial distribution. These are replications on fresh positions for the same six proposals. No online allocation mechanism or sustained learning improvement was demonstrated.

## Verification and next test

The independent Python replay matched XIV and incumbent first moves and complete guarantees across 79,872 ordinary roots and 16,896 disagreement cases. It reconstructed XIV's 39,936 paired totals, 79,872 individual games. The additional allocation test checked 3,072 more exact disagreements and both judges' estimates. The notebook reproduces the two allocation exchanges from raw records. Offline Chromium passed at 1440×900 and 390×844. Timed successful CPU segments total about 275 seconds, including independent checks, excluding earlier teaching of historical players, build, browser, backup and some summaries. About 16 MiB of research records and code. One low-priority worker, single-threaded numeric libraries, no GPU, bounded memory and a 3 GiB local disk floor.

Next test whether an autonomous learner can calibrate each new term using a small fixed allowance of outcome-only experience. Hold the within-term ranking fixed. Compare zero-shot allocation, a shared threshold, a per-term prior and matched random allocation on new histories. Measure gains and losses at natural activation frequencies. Keep exact answers outside learning.
