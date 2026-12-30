# Zero VII · Choosing what to reuse

First promotion diagnostics on frozen Zero VI models. [Protocol](protocol.md) · [QLM Foundation note](qlm-foundation.md) · [Zero VI](../vi/README.md)

**Reuse of addresses and reuse of coefficients have different effects.** Transferring priorities alone led on average, with most of the observed advantage in the lower-budget teaching cohort. The weight edits show why discarding old coefficients from an existing player would be risky.

## Paired play

The historical result was already in VI as a secondary comparison. We specified the new test at 27465d4 before playing. Each row below covers the same 36 source and target fits. Each fit has 128 paired openings at 16 or 24 random placements, both colours, matched UCT 100 seeds and half a point per draw. There are 9,216 games per arm per panel. The fresh openings and opponent streams are new. There is no new training replication.

| Panel | P priorities | C priorities and weights | P minus C, pp with 95% interval | Histories ahead | Paired t p | Exact sign p |
|---|---:|---:|---:|---:|---:|---:|
| VI | 51.32% | 48.90% | +2.43 [0.42, 4.43] | 22/36 | .019 | .243 |
| New | 51.22% | 49.25% | +1.97 [0.21, 3.73] | 23/36 | .029 | .132 |

Mean-score intervals use paired Student differences across learner and opening panels, conditional on three inherited bases. The sign test ignores magnitudes. The advantage in the mean is more convincing than any claim about winning in a majority of histories. Tests are two-sided, unadjusted. These panels cannot be pooled as 72 histories.

For UCT 1,024 teaching, historical and new differences were +0.13 [−2.22, 2.48] and +0.50 [−1.65, 2.65]. With UCT 512 teaching they were +4.72 [1.63, 7.81] and +3.44 [0.62, 6.26]. Cohorts have different histories. The subgroup pattern alone cannot establish a causal dependence on teacher budget. The 90.3% ratio is the historical difference (P−A)/(S−A), with S scanning all ordinary columns during fitting. This describes observed score gaps and is neither a ceiling nor a measure of lifetime efficiency.

## Turn the previous solution on or off

The native examiner scores the same fitted downstream terms twice, toggling only the coefficients imported from the donor. No search by Zero. All four versions have the same feature menu priorities when fitted.

| During fitting | Play without old weights | Play with old weights | Effect of executing old weights |
|---|---:|---:|---:|
| Without old weights | P 51.22% | P+ 47.68% | −3.54 [−5.92, −1.15] pp |
| With old weights | C− 39.72% | C 49.25% | +9.52 [6.34, 12.71] pp |

The difference in these effects was +13.06 [10.34, 15.77] points, positive in 33/36 panels. When deployed with the old weights, P+ minus C was −1.57 [−4.07, 0.94]. Without them, P minus C− was +11.49 [7.89, 15.09]. The scorer fitted with old coefficients came to depend on them. The two fits acquired a mean of 10.19 and 11.83 distinct new addresses respectively, sharing 5.75. This is consistent with fitting residual errors around a different baseline. These observations do not establish that the previous solution prevented a particular discovery.

Without priority transfer, the new scratch A and weights-only B scored 41.55% and 43.55%. Priority gains were P−A +9.66 and C−B +5.69. Their difference was +3.97 [1.16, 6.78] points. The two forms of transfer overlap in benefit.

## Why did none of the 14 distinctions recur?

The examiner had retrospectively identified 14 source nodes across 10 of 12 D fits with exact representational witnesses. Each downstream problem imported a library with zero direct weights. Conditional priority terms were offered to the greedy optimiser alongside ordinary features. Logging all 64 candidates at every step reproduced all private trials and selected graphs in all 12 fits.

* Each of the 14 varied between legal actions on 84–1,100 downstream teaching positions, median 701.5. All changed some action contrasts relative to their unconditional pair.
* Across 16 selection opportunities per term, their best ranks ranged from 8 to 51, median 30. No term topped the gradient-based merit comparison. None reached the private gate in an actual proposal. Among all 137 gated menu entries, 26 reached first place at least once.
* Only one of the 14, history 11 node 1274, appeared as a direct parent of another candidate, once in each block. The other 13 had no such opportunity. The transfer menu replayed established links. It did not freely generate new parent links. A claim that all 14 failed as building blocks would therefore be unwarranted.
* The follow-up at 697f074 gave each of the 137 entries its own hypothetical first step, also fitting its ungated version. **10/14** certified conditions allowed a lower private cross-entropy than entry for one of the three usual step sizes. **6/14** also beat the best corresponding flat step. Among the other 123 conditions these counts were 84 and 58. A certificate does not identify a privileged class of useful future terms here.

Each isolated comparison uses the same private rows to choose the step size. No isolated proposal was published, trained into another player or qualified by fresh competitive play. These tiny imitation improvements are opportunities for reconsideration. They do not by themselves show that replacing the winning proposal would help. No solver evidence was supplied to the optimiser.

**Next test.** Reserve an equal number of slots for proposing new parent links under random, frequency and learned selection. Retain the existing no-reservation control. Estimate the marginal value of each slot over the ordinary proposal it displaces on independent practice tasks. Hide certificate membership until after fitting. Evaluate on new histories, charge the practice cost and test both causal link deletion and restoration.

## Reproduction

Run from the repository root with Python 3.12 and NumPy. SciPy is only required for the alternate statistical check. The first three commands replay archived complete games, reproduce the ranking summaries and independently check the paired statistics. They do not require teaching, a Rust build or network access.

```sh
python3 search-study/vii/paired.py check
python3 search-study/vii/menu_audit.py
python3 search-study/vii/statistics_check.py
```

For native reconstruction, follow the [VI build instructions](../vi/reproduce.md) through prepare.py in a disposable checkout. Recreate only the recorded splits, then the logged proposal trace. The last command also regenerates the openings and tests the two weight edits for every legal action on every starting board.

```sh
python3 search-study/vi/data.py
python3 search-study/vi/follow.py past later
python3 search-study/vi/economy.py split
python3 search-study/vii/menu_audit.py build scan
python3 search-study/vii/verify.py
```

The optional longer command `python3 search-study/vii/paired.py play` repeats UCT play if the temporary CPU logs are absent. Use a low-priority single process and yield to other work. On this run, six arms played 55,296 games in about 160 CPU seconds of native play. We checked all completed paths for legality and scores, excluded 428,418 earlier canonical position keys before drawing 4,608 new starts, and verified that the score contribution added to P equalled the one removed from C on 50,723 candidate moves. Costs exclude analysis and previous learning.

Files under results use JSON, compressed for the larger tables. In scan records the six counts are active, action-varying, and different action contrast from the flat version, first for discovery then private data. Ranks are one-based with first-in-menu tie breaking. Solo rows alternate conditional and flat, with pair indices, gate index, first proposed coefficient in millionths, starting loss and three trial losses in trillionths. See [archived](results/archive.json), [fresh](results/fresh.json) and [per-node](results/certified.json) results.

[Follow-up · Withdrawal and the value of descendants](transfer/README.md)
