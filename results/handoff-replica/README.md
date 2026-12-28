# CAPABILITY-007D · Preserving entry wins replicated on new experience

**Both refits kept all 1,473 entry guarantees. One added 15 and the other added 10.** The average increase was 12.5 history–board wins, with a paired 95% board interval of +7.5 to +18.5. This passes the [predeclared replication test](protocol.md). Direct scores rose too. The effect was small and the players were slower.

[Full results](summary.txt) · [Joint gains](overlap.txt) · [Training and examination separation](separation.txt) · [Frozen inputs](freeze.sha256) · [Draw counts](draws.txt) · [Original handoff study](../handoff/README.md)

## What replicated

The five historical specialists and the entry selector stayed frozen. The sixth specialist and its gate are a separate experimental branch. The frozen comparison reapplied the successful secondary rule from 007C without changing anything. A and B each learned the additional column and its gate again from fresh experience. They used the same historical calibration process, input boards and acceptance rule. No qualification board was used to train them. The independent solver supplied examination positions. It supplied no action targets to either learner.

The eight new panels contain 4,800 distinct forced-win boards. Six histories faced each board. Counts refer to the resulting 28,800 history–board pairs. Every claimed strategy survived all legal replies, with agreement between forward and reverse verification. A draw refutes a guarantee.

| Controller | Won | Kept entry | Gained | Lost | Beyond five | Kept from gen 100 |
|---|---:|---:|---:|---:|---:|---:|
| Entry | 1,473 | 1,473 | 0 | 0 | 0 | 1,174 / 1,399 |
| Frozen historical rule | 1,495 | 1,465 | 30 | 8 | 17 | 1,170 / 1,399 |
| Refit A | 1,488 | 1,473 | 15 | 0 | 8 | 1,174 / 1,399 |
| Refit B | 1,483 | 1,473 | 10 | 0 | 4 | 1,175 / 1,399 |

The unchanged historical gate transferred to new boards with +22 net (95% interval +10 to +35). It lost eight entry wins. The board intervals for A and B separately were +8 to +23 and +4 to +17. No threshold or model was chosen using these results. The intervals keep the six histories together for each board. They describe board sampling conditional on the fitted players. Two additional fits give limited information about variability across future training histories.

## What the totals hide

* The historical check sometimes chose entry for an entire history. A allowed the sixth specialist in two histories and B in four. History 2 supplied 11 of A's 15 gains. The frozen comparison activated in four histories.
* A [post-hoc identity check](overlap.txt) found 23 distinct additional history–board wins across 22 boards. Only two gains occurred in both refits. Neither shared gain was beyond the five. The 12 wins that required a larger repertoire differed completely across refits. Pooling gains across models does not produce a single stronger player.
* Generation 100 had 1,399 guaranteed wins. Entry had already lost 225 of them. A recovered none of those 225 and B recovered one. Original retention was 83.92% for A and 83.99% for B. Perfect preservation of the entering player leaves the earlier forgetting problem unresolved.
* The five-way switching oracle could win 3,124 cases. Within that set, entry won 1,473 (47.15%), A won 1,480 (47.38%) and B won 1,479 (47.34%). Each refit can also play moves outside the five. We did not estimate its own expanded ceiling here. Counting all its victories against the smaller denominator would mix these two questions.

## What it cost in ordinary play

Each controller played 288,120 direct games against MCTS-100. The ten opponent streams cover every four-move sequence in both colours and all six histories. The controller itself used zero search.

| Controller | Playing score | Change, pp | Sixth moves / decisions | Mean CPU per decision |
|---|---:|---:|---:|---:|
| Entry | 39.270% | — | 0 / 2,560,429 | 6.81 µs |
| Frozen historical rule | 40.346% | +1.076 | 18,596 / 2,487,569 | 16.42 µs |
| Refit A | 39.813% | +0.543 | 6,867 / 2,530,639 | 11.23 µs |
| Refit B | 39.952% | +0.682 | 6,735 / 2,529,361 | 14.91 µs |

Both refits beat entry on all ten opponent streams in aggregate. Their mean change was +0.613 percentage points (paired stream interval +0.583 to +0.643). Averages over streams can hide differences by history. For example, B scored slightly below entry in history 1. Each refit took the sixth move on roughly 0.27% of decisions. Whenever a gate is enabled the implementation still evaluates the additional proposal and overlapping templates. Timing is descriptive under concurrent machine load. Equal-time strength remains open.

## Reproduction

* Run `python3 scripts/handoff-replica-audit.py` for the main comparison. The script checks each selected threshold and all joint and clustered totals, including the requirement that a closed gate follows entry. Run `python3 scripts/handoff-overlap.py` for the secondary overlap analysis.
* Run `python3 scripts/achievable-separation.py` with the original local work directories to reproduce [the root audit](separation.txt). The 7,084,370 exclusions include earlier examination roots, the historical calibration source boards and both refits' recorded experience. Deduplication allows reflection. Transient rollout states and descendants are outside this check.
* Run `bash scripts/handoff-replica.sh` with the retained inputs to reconstruct both fits and all match streams under unused paths. The optional `--fresh` mode draws new panels using this experiment's original exclusion plan. For later research extend the mask to include these eight spent panels first. See [rebuilding all stages](../achievable/README.md#offline-inspection-and-verification) for a replay from the archived baseline.

All three experimental players remain offline research variants. The one-pass default at `9cfbc75` is unchanged.
