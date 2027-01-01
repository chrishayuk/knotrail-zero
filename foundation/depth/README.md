# Foundation 2 · How far back can Zero take over?

**Keep Foundation 1. Keep the six-empty player as the experimental comparator.** An eight-empty extension repeatedly captured additional guaranteed victories. A player allowed to intervene through 16 empties beat Foundation 1 Direct on two opening examinations, yet fresh extensions scored 49.97% directly against their own six-empty predecessors. The extra capability has a narrower scope than a competitive replacement.

[Play the recorded strategy](Board152.html) · [Run the notebook](HowFarBack.ipynb) · [Protocol](PLAN.md) · [Reproduction](RUN.md)

## A move outside the earlier choices

On fresh-cohort position 152, the three frozen Othello VALUE players offer C8, E8 and C8. The six-empty variants also start with C8. Independent minimax over the complete remainder gives these final disc margins for the first player.

| F1 | H3 | A5 | C8 | E8 |
|---:|---:|---:|---:|---:|
| −14 | **+22** | −8 | −8 | −8 |

Only H3 can force a win. **All six extensions proposed H3 and won against every legal reply.** The actual players guarantee at least four discs for fit 1 and twelve for fits 2–6. The +22 assumes optimal play by both sides after H3. The teacher using only A on subsequent turns also produced six successes with equal evidence. This shows the value of considering new moves. It supplies no evidence that this move required inheritance.

This example was selected after scoring. The [post-freeze audit](frontier.py) found four of 128 initial and five of 256 fresh eight-empty positions where all three source proposals fail to guarantee a win even with perfect subsequent play and at least one extension wins against all replies. There were 69 and 154 theoretically winnable roots. The notebook independently solves position 152 and checks the policy streams. It also replays an improvement on board 27 and a regression on board 35 in the first population. No claim of mathematical novelty under arbitrary reweighting follows.

## The competitive ladder

Each cell is score against the corresponding Foundation 1 Direct player A. A draw counts half. The same starts are played from both seats for every player. Six training histories share each opening. The second panel used additional starts with the same frozen players.

| Latest authorised horizon | Othello 256 pairs | Othello 512 more | Connect Four 256 pairs | Connect Four 512 more |
|---|---:|---:|---:|---:|
| A against itself | 50.00 | 50.00 | 50.00 | 50.00 |
| 2 | 51.27 | — | 50.00 | — |
| 4 | 52.15 | — | 49.97 | — |
| 6 | 52.62 | 54.33 | 49.79 | 49.84 |
| 8 | 53.43 | — | 48.73 | — |
| 10 | 54.72 | — | 48.73 | — |
| 12 | 53.89 | — | 48.52 | — |
| 16 | 54.65 | 56.34 | 48.31 | 47.85 |
| 32 | 49.43 | — | — | — |
| Full coverage allowed | 47.36 | 47.71 | 48.31 | 47.85 |

Horizon denotes the earliest band permitted to play. Failed screens leave A in charge of that band. Among the six Othello fits, 5, 4, 5, 4, 2 and 1 passed at 8, 10, 12, 16, 32 and 60 respectively. Only three fits changed above 16. Forcing every Othello band dropped the initial full-game score to 34.78%. Two wide bands, fewer examples and extrapolation before ply eight prevent any conclusion about the best achievable full-game strength. No Connect Four full-game band passed.

**The registered 16 versus six primary missed its gate.** The Othello difference was +2.03 points on 256 starts, with halves +2.41 and +1.66. The 95% interval over paired starts was [−0.10, +4.17] and over fits [−0.21, +4.27]. On 512 additional starts it was +2.01 [+0.49, +3.53] over starts and [+0.12, +3.90] over fits. The 16 player recorded 3,398 wins, 127 draws and 2,619 losses against A there. All six beat A on both examinations. Five of six improved over six on the second panel. The score against A on that panel was 56.34% [55.12, 57.56] over starts.

**Fresh extensions gave a weaker result.** We trained on new positions over the six other historical prefixes and used 256 new pairs. The inherited player scored 54.10% against A and the six-empty player 53.63%, a difference of +0.47 [−1.68, +2.62] over openings and [−1.88, +2.82] over histories. In the direct match against its own predecessor it scored 1,493 wins, 84 draws and 1,495 losses, or 49.97% [48.37, 51.57] over starts and [46.27, 53.66] over histories. Changing the opponent matters.

**Connect Four transfer failed.** On the opening repeat, 16 lost 139 previously won games and gained 10 compared with A across the six paired histories. Its difference from A was −2.15 points [−2.63, −1.67] over starts and [−4.11, −0.19] over fits. All six kept the same 107 of 128 guaranteed wins as A on the six-empty roots. Forcing all bands scored 37.17% on the first starts. The training objective compared all legal actions successfully, yet approving a layer from a few positive private outcomes proved unreliable.

### Othello opponent pilots

64 separate paired openings per opponent, all six fits. No external opponents participated in teaching or admission. The intervals refer to the within-opening change from six to 16.

| Opponent | A | Six | 16 | Full allowed | Change in points and 95% interval |
|---|---:|---:|---:|---:|---|
| UCT 1,000 | 37.89 | 41.02 | 38.09 | 35.74 | −2.93 [−7.72, +1.86] |
| Edax 4.6 level 1 | 10.55 | 13.93 | 13.09 | 11.59 | −0.85 [−3.17, +1.48] |
| AlphaZero General Direct | 21.48 | 21.81 | 24.87 | 22.46 | +3.06 [−1.29, +7.41] |

These pilots establish no reliable external advantage. Edax ran single-task without its book, with a shared engine and identical path answers reused within a seat. Internal table state could affect divergent games. UCT uses common seeds by opening, seat and turn, with no call on forced moves. The external neural model runs on CPU only as an opponent. Neither search costs nor strength are matched across opponent families. From the standard Othello start the 16 player scored 41.67% over both seats averaged across fits. That is one start.

## What improved reliably?

A guaranteed win means the frozen policy wins against every legal opponent continuation from that root, including passes. A single legal draw or defeat refutes it. Counts pool six histories for accounting only. Every fit has its own set of wins.

| Eight empty squares | Six wins | Retained | Gained | Lost | Extended wins | Change in share |
|---|---:|---:|---:|---:|---:|---:|
| 128 roots × 6 | 252 | 245 | 38 | 7 | 283 | +4.04 pp |
| 256 fresh roots × 6 | 625 | 604 | 86 | 21 | 690 | +4.23 pp |

The first change has a 95% interval of [+0.94, +7.14] over roots and [+1.64, +6.44] over histories. The second has [+1.68, +6.78] and [+3.28, +5.18]. Every fresh extension improved, by 8–14 wins per fit. The equal-evidence A teacher gained 94 and lost 28 on the fresh panel. These are acquisitions **and** regressions. At six empties, extending earlier play preserves every decision structurally because the final bands are unchanged. The 308 inherited guarantees on 128 roots × six histories at that depth include 115 gains and 11 losses relative to A.

All intervals are paired t approximations. We first average both colours and then average over either histories or roots to form the other sampling unit. These separate intervals do not jointly adjust for both sources of uncertainty. Exploratory comparisons share panels and have no multiplicity correction. No player was selected from these assessments.

## Did inheritance pay for itself?

Three arms used the same inherited six-empty policy at execution. Only the generation of subsequent teaching labels and the quantity of evidence differ. Inherited plays its admitted policies on later own turns. Equal uses A on those turns. Priced uses A and adds 154 discovery and 57 screen roots per band. All use common action streams on shared roots. Their labels compare every move by two terminal continuations, one against A and one against a uniform player. The primary six-empty prefix uses its historical four continuations instead.

| Second cohort, through 16 | Extra roots | Extra continuations | Simulated plies | Initial CPU s | Score vs A |
|---|---:|---:|---:|---:|---:|
| Inherited | 8,448 | 113,896 | 1,373,314 | 26.77 | 54.10% |
| Equal | 8,448 | 113,896 | 1,345,809 | 16.09 | 53.34% |
| Priced | 13,512 | 181,898 | 2,147,763 | 26.71 | 54.43% |

The inherited difference was +0.76 points versus Equal and −0.33 versus Priced. Both intervals include zero by openings and histories. These costs include label generation, additive fit and private scoring. They exclude root generation, database I/O, builds, audits, product controls and administrative work. The first timed runs cleared continuation caches but allowed reuse of some NOVEL regression observations between arms. The price was fixed from the first cohort before the second run. Wall time, CPU and simulated positions are distinct.

Each second-cohort arm also owes the same 19,008 historical roots and 238,708 continuation lines (1,194,107 plies) for its original six-empty evidence. That brings the totals to 352,604 versus 420,606 lines for Inherited/Equal versus Priced. The original six-prefix cohort cost 238,948 lines. With 113,518 additional lines per 16 arm its total was 352,466. These are generated lines including reserved checks. The archival NOVEL results record campaign CPU, with no clean allocation to one prefix or the full prehistory of A. Absolute lifetime CPU parity remains unestablished.

On the first cohort the independent-from-start control also used A-labelled historical bands at two, four and six. Its repeat score was 54.92% versus 56.34% for inherited. The +1.42 estimate had a fit interval of [−2.63, +5.48]. Holding the execution prefix constant instead gave +1.69 [−2.25, +5.64]. In the first 256 pairs, fitted product additions scored 52.86%, random product additions 54.85%, mandatory additive changes 54.15%, and withdrawing the intermediate 8–12 layers after learning 53.66%. There is no reliable advantage over simpler growth or evidence replacement. The 8–12 withdrawal retains the 16 band only where admitted.

The experimental investment rule priced one game point per 100,000 simulated plies, including rejected work. It chose the complete prefix with greatest summed positive private credit after costs over histories 0–2, a proxy that favours long schedules and ignores interactions. This screening alone consumed 149,948 Othello continuations and 47.61 timed CPU seconds. It chose A teaching through 16. The held three histories beat six by 0.10 and 0.46 points on the two opening panels, both inconclusive. Connect Four chose inherited through eight and scored 48.73% across all six on the first panel. This rule buys no demonstrated advantage. It is a local research control rather than a Learn product feature.

## Architecture and limits

* Zero supplies the games, coarse time bands, immediate-successor features, source policies, ridge regression, product catalogue, sampled opponent roles, price and positive-gain admission test. The learner estimates move scores within each position. No action is excluded because a source player failed to offer it. Search-free inference computes two Direct votes, so it need not be cheaper than A. The Connect Four adapter counts gravity-supported cells and contiguous segment occupancies using the supplied game geometry. It receives the public terminal flag and separately fitted weights.
* Learn 0.2.0-alpha.1 with Core 0.10.2 records laboratory acquisitions, evidence digests, permission decisions and actual promotion parents through the existing alpha consumer. Reopened grants determine which earlier policies may teach. Execution uses a separate view. The labels, root receipts and coefficients are retained. The older product-policy teacher for the Othello prefix remains external ancestry. Records mark provenance incomplete. The construction is reproducible from receipts, without a claim of independent origins for every historical ancestor.
* Product, random, forced and withdrawal variants are offline interventions on the main teaching tapes. Deployment masks are reversible. These variants received no production permissions. No new general transformation engine was introduced. The native binary executes numeric snapshots using the frozen game adapters. It is a research executable outside the live permissions service.
* Every new root is checked against the known exclusions, including symmetry at the root. This does not exclude all transpositions, shared prefixes or unseen historical exposure. Openings alternate eight and sixteen placements. Othello sampling restarts on a forced pass during the prefix. Connect Four samples legal paths conditioned on no terminal move and can yield unusually tactical late positions. These populations differ from a natural championship distribution.

**Next test.** Keep the eight-empty finding and freeze two alternatives before changing the model. Train distinct 17–20 and 21–24 bands with the same number of examples per empty count as the successful late bands. Compare the marginal contribution of each against its actual predecessor in full games and against an independent opponent. Make the cheaper A teacher a mandatory control. For Learn, keep the label-producing policy, execution policy, evidence bill and protected wins independently inspectable. For QLM the comparable comparison would expand candidate coverage first and then test the same candidates with and without inherited continuation labels. No language benefit follows from these games.

### Timing and restoration audit

A second execution regenerated all 72 fresh arm-by-band trials with the NOVEL feature, legal move and source caches cleared before each trial as well. All continuation streams, fitted coefficients, histories, reopened views and frozen players matched their stored bytes. The [cold timing receipts](results/t-cold.jsonl) gave **38.36 s inherited, 24.40 s equal and 37.83 s priced**. Priced and inherited were within 1.4% on the second run despite different host load. The evidence-matched alternative remained cheaper. Use within-run comparisons only.

The first Othello acquisition pass consumed 147.02 CPU seconds including staging and separate controls after root generation, versus 31.06 for Connect Four. Sampled peak trainer RSS reached 721 MiB and 311 MiB respectively. The fresh extension pass consumed 131.23 CPU seconds including root preparation and Learn reconstruction. Its cold replay consumed 186.99. These broader process totals include work outside the per-arm table. The research directory is about 19 MiB. External engines, historical player assets, builds and scratch databases are excluded. No browser player or deployment has been qualified.
