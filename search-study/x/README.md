# Zero X · Learning when to change

[Step through the intervention offline](Judgement.html) · [Executable notebook](Judgement.ipynb) · [Reproduction](reproduce.md) · [Primary protocol](protocol.md)

**Zero did not reliably beat its frozen starting player while preserving its original capabilities.** Deferring decisions reduced how often Zero changed. After matching the number of changes, the initial evidence that it protected old capabilities did not replicate on new downstream histories.

The most instructive example comes from history 0. The deferred learner stayed unchanged for nine lessons. On the tenth it accepted an eight-term revision proposed in lesson nine. It scored 62.30% against its predecessor over 256 games. The number of guaranteed wins remained exactly 189. Seven old guarantees disappeared and seven new ones replaced them. The [replay](Judgement.html) exposes all fourteen changes. This is a selected example, not a representative result.

## How much improvement was available?

We first revisited Zero IX's two private and two independent UCT 100 game samples. The nine branches per history share ancestry. These retrospective observations helped design X.

* With 16 opening pairs per private tournament, one of twelve winners repeated. Two independent uniform choices would match 1.33 times in expectation. The top threes shared 1.25 entries on average, compared with one under independent uniform rankings. The mean rank correlation was 0.088 [−0.137, 0.312].
* In the private games, first place led second by 6.64 percentage points. On the two outside samples pooled, the mean advantage shrank to 2.70 [−0.06, 5.46].
* Doubling the private selection budget by pooling the 16-pair samples gained 1.25 points [−1.22, 3.72] over the mean of the separate selections. The pooled pick still trailed entry by 2.08. On separate 32-pair samples, three winners repeated. Testing each of those winners on the opposite panel yielded −2.96 points [−8.12, 2.20] versus entry.
* Even the most flattering estimate, picking the maximum on the pooled outside scores themselves, was only +1.46 points [−2.87, 5.79] above entry. This is a biased sample maximum. No independent superiority was established.

[Archived rank calculations](results/opportunity.json)

## Ten opportunities to change

The [registered comparison](protocol.md) used twelve inherited VII checkpoints across three base scorers. Each received an independently seeded downstream stream. Within history the arms shared every training and private board, UCT 64 label, menu seed and opportunity. Each lesson used 120 discovery examples, 72 private prediction checks and 32 paired private starts. The learning operator considered 64 coordinates and proposed eight joint additions. We fixed the full-rate private graph trial before seeing its outcomes. This differs from IX's choice among three rates. A proposal depends on the current graph, so later offers can differ across arms.

Private games compared the proposed and current players against frozen entry on the same starts. Behavioural qualification required a positive difference. Conservative qualification required more than 2.040 paired standard errors. Deferred qualification suspended a candidate with a nonnegative first 16-pair result. At the next opportunity it required strictly positive independent confirmation on 16 pairs and a positive combined gain. Confirmation superseded the simultaneous new proposal. Remaining offers stayed out of execution. There was no extra eleventh round. All arms could hold, with the unconditional control taking every nonzero offer.

**The primary deferred player scored 50.10% [46.23, 53.97] directly against entry.** Five histories finished above 50%, two tied and five finished below. It lost 53 original guarantees and added 40. The registered test required both a lower bound above 50% and zero lost original guarantees. Neither condition held.

| Rule | Deployed / 120 | Histories unchanged | Direct vs entry, 95% interval | Original lost | Added at end | Final guarantees | UCT 100 pilot |
|---|---:|---:|---:|---:|---:|---:|---:|
| Frozen | 0 | 12 | 50.00% by symmetry | 0 | 0 | 2,205 | 50.59% |
| Unconditional | 120 | 0 | 36.41% [31.14, 41.68] | 170 | 122 | 2,157 | 42.84% |
| Predictive | 75 | 0 | 38.38% [34.18, 42.58] | 123 | 110 | 2,192 | 47.59% |
| Behavioural | 44 | 1 | 44.12% [40.40, 47.84] | 111 | 87 | 2,181 | 52.21% |
| Conservative | 2 | 10 | 49.59% [47.97, 51.22] | 24 | 20 | 2,201 | 51.11% |
| Deferred | 14 | 2 | 50.10% [46.23, 53.97] | 53 | 40 | 2,192 | 52.21% |

Each direct comparison covers 128 fresh pairs per history, 3,072 games per arm. Each UCT pilot covers 32 separate pairs per history. The latter is a different opponent and population. There was no inference search in Zero. All counts refer to history–board identities on 512 shared fresh six-empty boards. A guarantee requires the fixed player to win against every legal reply. The teacher and the qualification rules had no access to those labels.

Of 36 suspended proposals, 14 were confirmed, 18 failed and four remained unresolved at the end. Four deployments improved the total, two broke even and eight reduced it. Only one deployment added a first-time win without a loss on that step. Deferral kept 2,152 of 2,205 original wins at the endpoint and 2,150 continuously. Across steps it added 43 first-time wins, recovered two and lost 58. Predictive and deferred reached the same 2,192 total with very different turnover. The two conservative deployments each lost net guarantees. We found 29 unadopted deferred-arm offers that would have improved the immediate guarantee count in their original contexts. This hindsight label ignores later effects.

[Complete per-root trajectories](results/trajectories.gz) · [Means, contrasts and curves](results/summary.json)

## How good was the menu?

The [private endpoint comparison](ranking.md) ranked five completed players per history before the independent matches. The winner averaged 50.99% [47.84, 54.15] versus entry. The difference from the runner-up was +2.33 points [−0.98, 5.63]. Allowing a veto at 50% yielded 51.66% [49.05, 54.27] and lost 19 original guarantees. Seven winners repeated between 16-pair halves. Three full rankings tied at the top, and many cautious players were identical to entry. The same seeded tie order can inflate repeated choices. Even picking the best observed direct result after seeing the test games averaged only 52.20% [49.74, 54.66]. This does not bound other possible learners.

## Changing less often versus choosing well

We [enumerated every feasible delayed schedule](frequency.md) at the actual adoption count in each history. A deployed offer changes the graph from which later proposals are derived. We therefore rebuilt the downstream offers when their parent changed. The comparator averages schedules within history and then gives each history equal weight. A zero-change history contributes zero difference.

| Conditional comparison | First downstream streams | Fresh downstream replication |
|---|---:|---:|
| Deployments | 14 | 16 |
| Feasible schedules | 156 | 193 |
| Deferred vs entry on fresh starts | 49.24% | 47.72% |
| Matched random timing vs entry | 47.01% | 46.43% |
| Deferred lead over random timing | +2.22 pp [−0.93, 5.38] | +1.29 pp [−0.05, 2.63] |
| Original guarantees saved vs random, per history | +1.90 [0.28, 3.51] | +0.29 [−1.56, 2.14] |
| Net guarantee difference vs random, per history | +1.42 [0.31, 2.52] | −0.05 [−1.57, 1.47] |

The first column uses the original policies on a second independent panel. The [replication](replication.md) changed all downstream teaching, qualification and evaluation streams, retaining the inherited starting players. It missed its prespecified protection criterion. The repeated learner scored 47.72% [45.53, 49.92] against entry, lost 78 of 2,064 original wins and added 50. Only 1,983 originals survived continuously. No evidence here supports reliable cumulative improvement.

**A hindsight exception failed a larger test.** Only one of the 349 related schedules finished above 50% and lost zero original guarantees on its measured panel. History 7, adopting only offer six, scored 50.59% and added one. We [froze that single exception](exception.md) before challenging it on 512 new paired starts and 2,048 new endgames. It scored 48.34% [45.85, 50.83], lost four of 704 original guarantees and gained nine. Net improvement in endgames coexisted with lost capabilities. This interval uses openings for one fixed player pair. No alternate schedule was substituted.

[Matched schedule results](results/followup/summary.json) · [Replication](results/replication/summary.json) · [Exception](results/exception/summary.json)

## Can Zero borrow useful discoveries from other futures?

The [transplant study](splice.md) gave two new recipients the same screening and confirmation panels at every step. One could import only the unconditional branch's eight-term block. The other could select from all distinct proposed blocks of the five original branches. Each considered the block's performance on its own graph and required two positive paired samples. Only these ungated additions were eligible. Accepted combinations were reconstructed and reopened as native graph objects.

| Recipient | Deployments | Score vs entry | Lost originals | Final additions |
|---|---:|---:|---:|---:|
| Restricted | 19 | 50.36% | 41 | 40 |
| All branches | 29 | 48.58% | 60 | 40 |

Fourteen pooled imports came from offers never deployed by any of their originating branches. Of those imports five increased the immediate guarantee count, three were neutral and six decreased it. Some unused alternatives helped in a new context. The pooled procedure changed more often, scored 1.77 points lower [−4.24, 0.70] and finished with 1.58 fewer guarantees per history [−2.90, −0.27]. This does not isolate menu size from acceptance rate. It also does not address transplantation of conditional descendants. Both recipients were evaluated on the second panel with 2,286 entry guarantees.

## Developmental value

On the second lesson we compared a fresh update with a matched one that could consume the first eight additions as activation gates with zero direct weights. The two pre-update score digests were identical over all discovery and private prediction actions. The supplied gate assignment rotated those eight activations across the first 32 coordinates. Nine of twelve histories selected conditional terms, 34 of 96 additions in all. This changed what could be acquired. Its direct match score was 45.54% versus 48.67% for the ungated update, a difference of −3.13 points [−7.77, 1.52]. The gated computations remain available during execution of their children. This is a test of granting structural access to a silent parent.

A separate path executed the first update while learning the second. Its score was 43.42%. Suppressing the first update's scoring weights afterwards yielded 47.40%, a difference from independent second-only learning of −1.27 [−5.51, 2.97]. It does not establish an advantage from temporary support. The first two updates were forced in this diagnostic. No future value predictor was trained.

## What Knotrail Learn should preserve

Represent the proposal, its origin, the recipient and the evidence for each permission separately. A suspended block has a private graph pin even while the main policy is unchanged. Confirmation can publish an older proposal, superseding a concurrent offer. A zero-weight computation can remain available for discovery. The same block may deserve different decisions on different recipients. These are experimental roles in Zero. No shared engine or QLM API was changed.

The next test should establish more useful proposals before adding a more elaborate selector. On the same inherited players, branch individual terms or smaller groups within each eight-term offer. Compare the resulting opportunity for gain with the intact block at equal investigation cost. Freeze candidates before independent evaluation, require preservation, and include rate-matched random adoption from the start. If the opportunity remains small, change the acquisition objective.

## Audit and limits

The native graph reader exposed private trial zero. Source operators, learning rates, supplied addresses, activation tests, timing rules and vetoes are researcher-defined. Zero learned the terms and weights. A separate Rust adapter executed direct matches locally. Model qualification preceded the exact assessment. An independent array checker replayed matches and verified legal first-action values. A second traversal checked the 103 individual guarantee changes across all 14 primary deferred deployments, reproducing 1,111 terminal lines with compiled action scores. The [stored worst paths](results/defences.gz) illustrate outcomes. A single winning line alone cannot certify a strategy.

The primary study verified 1,904,530 compiled action scores across 452 native proposal calls including the developmental checks. Equal proposals from identical incumbents were reused. The recorded CPU components were 42.15 s for matched inputs, 36.48 s for fitting and parity checks, 23.99 s for private games and orchestration, 6.49 s for ranking and reconstruction, 31.14 s for primary assessment, 23.69 s for transplants, 6.78 s for timing, 26.90 s for their joint qualification, 68.86 s for the repeated histories and 29.66 s for their qualification. The exceptional pair added 8.37 s. These figures exclude upstream acquisition, builds, retries, some sampling, separate audits and waiting. [Costs](results/costs.json) · [Exception cost](results/exception/cpu.json).

Except for the single exception, intervals are descriptive paired Student 95% intervals over the twelve downstream histories conditional on the three common base scorers and shared test boards. The stream replication is conditional on those same checkpoints. Neither the 349 schedules nor the games are independent training replicas. Exploratory contrasts have no multiplicity adjustment. A guarantee is local to a fixed policy, board and rules. None establishes global Othello mastery. No competitive reference changed.
