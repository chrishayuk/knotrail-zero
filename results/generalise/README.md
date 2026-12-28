# GENERALISE · Can a frozen bank keep improving?

[Protocol](protocol.md) · [Exploratory panels](panels.txt) · [Sealed counts](sealed.txt) · [Column definitions](columns.md) · [Previous study](../select/README.md)

**The 1,000-step selector won more than the 500-step selector on all four new tactical samples. Neither qualification target was met on the final holdout.** Across those samples it converted almost exactly the same number of openings into viable starts (1,311 versus 1,312), yet finished 35 more strategies. In 622 of its 827 remaining failures (75.2%), a perfect switcher could still have won after the chosen opening.

Each tactical sample contains 600 distinct roots after exclusions, shared across the six histories. Counts are history and position pairs. The oracle may reconsider which of five frozen policies to follow after each defence. The deployed selector never searches.

| Sample | Original | 250 | 500 | 750 | 1,000 | Switching oracle | Original identities at 1,000 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Historical | 146 | 148 | 145 | 146 | 149 | 362 | 125 |
| Previous SELECT holdout | 182 | 200 | 214 | 210 | 212 | 392 | 160 |
| Replication 1 | 179 | 182 | 180 | 186 | 195 | 422 | 153 |
| Replication 2 | 149 | 150 | 142 | 148 | 148 | 347 | 126 |
| Replication 3 | 159 | 154 | 155 | 156 | 161 | 352 | 135 |
| **Final holdout** | **177** | **182** | **177** | **189** | **185** | **395** | **151** |

On the three replications the improvement was 27 wins, with a paired 95% bootstrap interval of +11 to +44. The [new stream](stream.txt) was drawn after [freezing the players and protocol](freeze.sha256). Its gain of eight has an interval of −2 to +19. The 750-step player scored higher there, but the registered endpoint is 1,000. Of the 177 original identities, 151 survived and 26 were lost, with 34 added. Of the 177 at step 500, 167 survived. Seven final wins lay outside the union of all five specialists. The 185/395 realised (46.8%) and 151/177 retained (85.3%) fall short of the 55% and 90% goals. These measurements do not establish sustained cumulative improvement.

This is an independently drawn local evaluation. Two local traversals agreed on all 36,000 final checks (600 boards × six histories × ten methods). They share feature definitions. Neither an external evaluator nor an independent new set of training histories was involved. The stream has now been used.
## Why did the earlier 600-root panels differ?

The same generator produced both. In the earlier study, 36 of the 69 extra wins were already present in the original two-policy selector's totals (182 versus 146). The remaining 33 are the difference between a net gain of 32 on one panel and a net loss of one on the other. This accounting does not identify a cause.

The most informative split is **where all five proposals agree at the root**. There were 218 such feasible cases in the historical population and 223 in the previous fresh one. The exact same SELECT-500 rule completed 97 versus 138 of them. That accounts for 41 of the 69 additional wins. Once all five policies agree on a feasible opening, any failure must occur later. A root-only measure of disagreement misses these differences.

The earlier selector's proof sizes were similar on those panels. Of its 146 and 182 wins, respectively, 40 (27.4%) and 46 (25.3%) required over 512 decision calls. The independent short-proof self-play comparison had only 47 of 1,063 (4.4%) in that range. The sampling rule favours short strategies, though it also admits roots won quickly by another specialist. This supports a distribution effect between self-play and tactical exams. It does little to explain the difference between the two tactical samples. Repeated use of the training gate and differences in game sources remain confounded.

For the original SELECT-500 comparison, the 14.5 percentage point difference in realised opportunity had a board-cluster bootstrap interval of 6.2 to 22.9 points. We resampled 600 whole boards from each population independently, preserving all six results for each board, for 4,000 replicates. The interval conditions on the six trained histories. It is descriptive because these particular panels motivated the investigation. There is no known change of generator between them.
## What can the selector learn from the proposals?

Across the three new replication samples, SELECT-1000 completed 504 of 1,121 feasible strategies. It preserved a switching win on the first action in 963 cases. Of the remaining 617 missed strategies, **459 (74.4%) were lost after a viable opening**. In this diagnostic we force the selected first move, allow every legal reply and then ask whether perfect switching can win from each reply. A feasible opening can still demand later decisions that are hard for the deployed selector.

| Largest vote at the root | Feasible | Viable first decision | Complete at 500 | Complete at 1,000 |
|---|---:|---:|---:|---:|
| All five agree | 681 | 681 | 350 | 368 |
| Four agree | 217 | 144 | 68 | 70 |
| Three agree | 192 | 126 | 55 | 61 |
| At most two agree | 31 | 12 | 4 | 5 |

Agreement at the opening accounted for 18 of the 27 net gains. There is scant evidence for improved handling of very divided votes. Fitting on more divided votes first produced 475 wins against 467 for random disagreements under the same verifier budget, before promotion. The separate 1,800 self-play roots reversed that ordering, 1,410 versus 1,418.

For each history and panel separately, group disputed feasible roots by the selector's ordered voting groups and original expert ID. An arbitrarily large lookup with hindsight, forced to use the same proposal index for identical observations, could preserve 412 of 440 disputed openings. The full template features distinguish all 440 observations within those groups of roots. The deployed selector preserves just 282. Every full observation was a singleton, so a perfect lookup here says nothing about prediction on another board. The comparison bounds losses due to identical inputs **at the root only**. It does not bound the cost of inferring the right action or prove how much of the switching oracle is learnable across an entire strategy.

At step 1,000 the promoted selector kept 414 of the original 487, losing 73 and adding 90. Only 387 survived at all four sampled dates. Relative to step 500, it kept 457, lost 20 and gained 47. Twenty-four wins were outside the union of the five specialists, up from 16. The ordinary match comparison also improved slightly. Together these results support continued acquisition over this interval with unresolved retention.

On the four new tactical samples combined, retention fell with the original proof size. It was 91/95 (95.8%) for 1–16 calls, 174/197 (88.3%) for 17–64, 197/241 (81.7%) for 65–512 and 103/131 (78.6%) above 512. These counts describe a player's verification workload, including branching and repeated positions. They do not measure minimum strategy length.

The next test should follow defensive replies **after** a viable opening, including openings with unanimous votes. For training, generate new self-play branches and use the same bounded continuation verifier. Reserve the switching oracle for measurement. Track losses and gains by proof size at a fixed proof budget, and compare with extending the current rule unchanged.

## What the comparisons isolate

The [SELECT study](../select/README.md) kept the five historical specialists frozen. We repeated its 500 updates and continued to 1,000 with exactly the same learning rule. All 480 earlier rule files, probe counts and promotion ledgers reproduced. Only four incumbents changed in the second half. The final revisions were 250, 400, 900, 775, 525 and 950 in history order 101, 102, 103, 1, 2, 3. Internal retention went from 3,593 to 3,585 out of 3,713. New strategies on this internal sample can be purchased at the expense of earlier ones within the 95% floor.

The two earlier examination panels are exposed benchmarks. We detected one canonical historical root in seed 1's extended probes and zero in the previous fresh population. We kept the original populations intact for comparability. All three additional replication panels and the independently seeded final panel exclude the earlier populations and recorded probes, including reflections. Incidental overlap with transient verification nodes is possible.

We also drew 300 unseen positions per history from new exploratory self-play using the SELECT-500 player. We required more than one call to assess the original selector and kept the first nontrivial win per game established by it or a specialist within 512 calls. This replicates the short-proof preference of internal qualification with a different source of games. The tactical generator instead asks for forceable wins that take more than five plies and excludes uninformative positions. It never supplies training labels.

### Verification budget

Uniform sampling spends zero proof calls on consensus, so at equal proof expenditure it reaches the same first 64 disagreements as uniform sampling restricted to disputes. The alternative prioritises positions with the smallest largest voting bloc, breaking ties in shuffled order. The verifier spent exactly 235,863,873 calls per arm across 6,000 matched updates. The prioritised arm found 36,168 informative contrasts versus 34,976, a 3.4% gain. The unqualified fits use the same self-play episodes. Only the promoted SELECT rule drives further games. Matching proof nodes does not equalise CPU cost.

### Direct play and consolidation

The 1,000-step player labelled 290,928 self-play positions. We fitted one multiclass averaged perceptron, using the final pass to average and retaining the 128 highest absolute coefficients on existing templates. This separate imitation experiment can produce actions outside the specialists' proposals. It reduces mean compiled payload from 271,425 bytes for the dictionary alone to 96,949 bytes. The full bank remains frozen.

Separately we calibrated a threshold on the score gap between the two highest move scores from the specialist chosen by the original selector. Above the threshold, play that move and pass its specialist ID forward. Otherwise run the full selector. Calibration permitted at most 1% disagreement among shortcuts and used a disjoint 55,705 positions. There were 175 errors among 17,635 early exits. Extra work on the remaining decisions outweighed the savings in these matches.

| Player | Points vs MCTS 100 | CPU µs per decision | Full votes skipped |
|---|---:|---:|---:|
| SELECT-500 | 38.93% | 4.93 | 0% |
| SELECT-1000 | 39.31% | 4.92 | 0% |
| Early exit | 39.50% | 6.13 | 37.4% |
| Standalone imitation | 34.41% | 0.92 | 100% |

Each method played 28,812 games with both colours on every four-move sequence, six histories and one new common opponent stream. The small differences between the first three scores need replication. Timing is from this run. No equal-time claim.

## Reproduction

The [protocol](protocol.md), [frozen manifest](freeze.sha256), [column definitions](columns.md), [game results](games.txt) and [overlap counts](overlap.txt) accompany the ledgers. The Rust source is part of the manifest. The prior SELECT manifest remains verifiable via [the archived sources](previous/).

From the root of this checkout run

```sh
python3 scripts/select-audit.py
python3 scripts/generalise-audit.py
cargo run --release --bin zero -- select --stage general-play --seed 101 --moves 4342
```

The play command returns column 4 with owner 1. Pass the last owner on the same side with `--owner`, using 5 for an initial decision. Select a method with `--method 1000`, `--method skip` or `--method small`. The [reproduction script](../../scripts/generalise.sh) requires the historical local work archives. The saved files support auditing and direct play without those archives. The study uses no inference search. The final holdout is spent and should never be reused as independent evidence.
