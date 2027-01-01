# Zero XI · Computational interference

**A single new scoring term improved head-to-head play and still destroyed two verified wins.** Splitting revisions uncovered useful alternatives in many more offers. Choosing the most attractive subset on the original positions rarely preserved its lossless behaviour on new ones. The ten-lesson test failed.

[Interactive experiment](Interference.html) · [Executable notebook](Interference.ipynb) · [Reproduction](reproduce.md) · [Original protocol](protocol.md) · [Autonomous rules](continuation.md) · [Exploratory checks](challenge.md) · [Final replication](address.md)

All work is local. VALUE, both championships, the website and other research projects remain unchanged. This study uses Zero X learners, not new production players.

## One discovery, two consequences

A retrospective screen found four individual slots among 960 with a strict gain, no observed losses and a score above 50% on both initial panels. All four use addresses absent from their incumbents. On a third, previously unseen panel of 2,048 roots and 512 paired starts, two lost prior wins. The other two were **the same address in one history**. History 11, lesson 8 (file index 7), slots 1 and 2 both count the conjunction of inputs 7 and 24. They added 9 and 8 guarantees respectively, lost none and scored 57.96% and 56.01%. The original Zero X predictive learner accepted the whole block. Its best zero-loss singleton by hindsight on the first panel was a different term, slot 4.

We [locked a fourth test](address.md) on this one history. Each alternative faced its own unchanged pre-lesson incumbent on the same 1,024 new starts with colours reversed, 2,048 games per alternative. The separate endgame panel had 8,192 new roots, including 2,901 incumbent guarantees.

| Frozen intervention | Mask | New | Lost | Direct score and 95% paired interval |
|---|---:|---:|---:|---:|
| First update alone | 1 | 16 | 2 | 57.28% [55.46, 59.09] |
| Second alone | 2 | 7 | 2 | 53.59% [51.84, 55.34] |
| All three updates to (7, 24) | 19 | 41 | 8 | 60.40% [58.44, 62.36] |
| Other five slots | 236 | 75 | 49 | 50.90% [49.02, 52.78] |
| Whole revision | 255 | 105 | 51 | 60.79% [58.85, 62.73] |

The primary single slot preserved 2,899 of 2,901 guarantees. **It failed the strict preservation criterion.** The three updates sum to one executable coefficient of −19,874. Compared with the whole block that address alone scored −0.39 percentage points [−2.89, +2.10] against their common opponent. This interval does not establish equivalence. Adding the address to the other five slots increased the score by 9.89 points [7.29, 12.48]. These are exploratory contrasts conditional on one selected history. They do not establish an autonomous way to find that address or a general playing-strength ranking.

Input 7 detects an empty adjacent diagonal. Input 24 detects that extending that diagonal by one more step leaves the board. The existing operator counts matching orientations, twice per matching diagonal because swapping axes duplicates it. The first update subtracts 9,488 integer units per count. The learner selected a supplied conjunction and weight. We decoded its meaning afterwards. This example uses local geometry without a permanence predicate.

* On root 257, Black originally chose F7 at 84,172 over E6 at 65,871. With the penalty, F7 falls to 65,196. E6 converts a loss against the worst reply into a guaranteed win.
* On root 6805, the same penalty reduces D2 from 429,930 to 410,954. F2 stays at 428,442. A guaranteed win becomes a forced defeat against the worst reply.

The array-based verifier replayed every opponent reply on all 18 changed roots for both policies (223 terminal leaves), using the compiled policy for move scores. The demonstration shows the 16 cases where the two recorded worst lines first diverge on the player's move. The other two diverge on opponent play. All 18 are retained.

## What was attainable? ATOMIC-001 through 005, 007 and 008

We took the 120 full-rate offers along the **predictive** Zero X trajectory, 12 histories × ten lessons. Each starts from the actual incumbent immediately before its proposal. The 349 schedules in X answer a different question. Here we hold each incumbent fixed and explore local changes. Eight ordered updates actually touch 2–7 distinct coordinates, mean 4.025. Of 960 slots, 862 reference an address absent from the starting term list for that offer. Repeated slots within an offer can share that distinction.

All 30,720 masks were tested twice. Frozen deletion keeps selected coefficients unchanged. Restricted refitting recomputes the selected coefficients in original order against the evolving residual, using the same 120 rows and frozen inherited terms. The original menu remains fixed. This is neither a new discovery run nor a global joint optimum. All full coefficients and full and empty win sets matched Zero X exactly. Refitting changed at least one guarantee on 10,229 masks and at least one paired score on 25,269. Masks can produce identical policies.

| Original panel of 512 six-empty roots | Whole | Frozen subsets | Restricted refits |
|---|---:|---:|---:|
| Offers allowing strict acquisition with zero losses | 5 | 80 | 71 |
| Among 45 originally rejected | 2 | 31 | 27 |
| Also above 50% on 32 paired starts | 1 | 70 | 61 |
| Single slot with lossless gain | — | 66 | 52 |
| Single slot with lossless gain and score above 50% | — | 42 | 27 |
| One effective coordinate allowing lossless gain | — | 74 | 60 |

The increase over whole revisions was 62.50 pp [55.80, 69.20] for deletion and 55.00 pp [48.65, 61.35] for refits. Of the 960 frozen singletons, 171 had a lossless gain, 145 on an absent address. Among 215 with a negative net change alone, 157 helped in some subset, 54 helped in the complete block and 92 helped even in a context excluding all other slots at the same coordinate. These are marginal net guarantee counts. An update can both gain and damage individual capabilities. In 46 offers a single deletion strictly enlarged the full win set without reducing paired score (40 for refits).

### Competitive frontier

Each cell averages the best available paired score per offer subject to retention of incumbent guaranteed wins. All thresholds allow unchanged. No score optimisation is performed on the fresh panel. The full row forces adoption. Detailed tradeoffs including minimal slot counts, maximum gains at zero loss, and minimum losses at any positive gain are in [frontier.gz](results/frontier.gz). In six offers no subset added a guarantee even allowing losses, in both modes.

| Retention floor | Frozen original | Frozen fresh | Refit original | Refit fresh |
|---|---:|---:|---:|---:|
| Whole | 47.57% | 47.45% | 47.57% | 47.45% |
| 100% | 56.51% | 49.90% | 55.17% | 49.89% |
| 99% | 58.52% | 49.90% | 57.32% | 49.73% |
| 95% | 60.32% | 50.15% | 59.19% | 49.97% |
| Unrestricted | 60.32% | 50.15% | 59.19% | 49.97% |

## Does a selected subset transfer?

Locked maximum acquisition with no loss was the primary comparison. On 1,024 unseen roots, **7 of 80** frozen choices repeated a lossless gain, including only two that also outscored the incumbent on 128 paired starts. Of the 80, 66 lost at least one prior win. Forty additional offers fell back to no change. The 120-offer score was 49.97% [49.50, 50.44], net −0.24 guarantees per offer [−0.78, +0.30]. Among nonempty choices alone it was 49.96%. Whole revisions achieved lossless gains in 2 of 120 fresh offers, neither among the original five successes. Restricted refitting repeated 5 of 71, two also above 50%. Minimum-size frozen choices repeated 8 of 80. See [confirmation](results/confirmation.json).

The larger panel made the criterion harder. Splitting it into equal halves, **80 and 78** offers admitted a lossless frozen gain in hindsight, yet the originally selected maximum repeated in just **17 and 9**. Only 13 offers admitted a common mask gaining without loss separately on all three 512-root panels. A less demanding pooled criterion found 58 offers with a gain somewhere and no loss anywhere. Relative to the exact average over uniformly chosen same-size subsets within each offer, the original maximum added 2.03 pp [−1.05, 5.11] to fresh lossless success and +0.13 [−0.20, +0.45] net guarantees per offer. Matching slot count does not equalise update magnitude. This post hoc comparison leaves selection value uncertain.

## Can Zero choose for itself? ATOMIC-006, 009 and 010

**Structural permission.** The native graph retained first-lesson updates at weight zero. On the second lesson every entry action score matched the absence control. The altered discovery menu allowed those updates to gate new candidates. In 9 of 12 histories it fitted gated slots, 34 of 96 total. Resulting choices differed on 423 of 2,304 lesson states. Score difference versus the ordinary menu against the same entry player was −1.40 pp [−4.61, 1.81]. The menu displaces ordinary candidates. This demonstrates separate authority, without isolating a benefit from parent availability alone.

**Cheap prediction.** On the original incumbents, choosing the largest individual held-out cross-entropy reduction found lossless gains in 18 offers against 66 attainable singles. Combining all individually positive terms reached 11 against 80 attainable subsets. These retrospective counts precede the direct-play acceptance gate.

**Autonomous continuation.** Each independent branch generated its own next proposal. The teacher remained disconnected. We reused X's 120 fitting rows, 72 prediction rows and 32 paired starts per lesson. Deployment required both strict held-out prediction improvement and a direct win rate including half draws above 50% against that branch's incumbent. Qualification used no solver labels. Fresh assessments used a separate 1,024 roots and 128 paired starts per history. Entries held 4,466 guarantees across history-root pairs.

| Branch | Accepted /120 | Lossless steps | New / recovered / lost events | Final gained / lost vs start | Final vs start |
|---|---:|---:|---:|---:|---:|
| Whole | 17 | 0 | 123 / 12 / 211 | 109 / 185 | 49.17% [47.08, 51.26] |
| Single | 46 | 3 | 78 / 9 / 141 | 74 / 128 | 47.80% [45.65, 49.95] |
| Combine | 26 | 0 | 127 / 22 / 223 | 114 / 188 | 46.19% [43.09, 49.30] |

Longest run was **one**. All 12 Single histories lost initial wins. The only perfectly preserving endpoints in the other two arms held through all ten steps. Optimal first-move accuracy changed by −0.48, −0.31 and −0.31 pp respectively. Fresh qualification failures were never used to retrain. The starting histories share three upstream scorers. Intervals above are descriptive two-sided 95% paired Student intervals over 12 history averages conditional on shared roots. The fourth test instead uses opening pairs within one history. No multiplicity correction. The common incumbent opponent differs between offers. None of these scores measures performance against UCT or external opponents.

## What to retain

Keep the observation, investigation, discovery, qualification, execution and retention permissions separate. Here muted terms can be observed, retained and promoted as gates. Subsets can challenge the incumbent privately. Only explicitly accepted terms score in continued play. Hindsight selections remain diagnostic. The experiment uses existing graph objects and local records for those roles. It does not implement a shared permission system.

Granularity was a real bottleneck on the measured positions. The ability to select a generalising, preservation-safe revision remains unresolved. The successful address is expressible in the existing vocabulary. The data do not establish that all failures stem from generalisation, or that better optimisation or representation could not help.

**Next experiment.** Keep the vocabulary fixed. Group repeated updates by address before granting scoring authority. Evaluate prospective qualification on disagreements induced by that address, including counterexamples with small incumbent margins. Compare with matched random disagreements and no change. Separate direct contribution, lost capability IDs and eligibility for future discovery. Require independent histories before generalising the (7, 24) finding.
