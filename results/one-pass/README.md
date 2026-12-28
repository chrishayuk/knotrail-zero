# ONE-PASS · The faster selector is the default

`Rule::act` now finds the active templates of each move once, for the votes and the scores together. `Rule::reference` keeps the published form as the definition. Tests require both to agree on the move and the controller, for all ten methods' saved rules in all six histories.

**Same player.** On the new default, GENERALISE was trained again for all 1,000 steps. All 1,008 rule files and ledgers, and every recorded training board, are identical to the published ones. So are the results of all 115,248 games in its match ledger.

**22–30% less CPU per decision in this build.**

| History | 101 | 102 | 103 | 1 | 2 | 3 |
|---|---:|---:|---:|---:|---:|---:|
| Cost against the published form | 0.734 | 0.762 | 0.752 | 0.704 | 0.760 | 0.775 |

These are medians of 75 paired rounds ([1](bench-1.txt), [2](bench-2.txt), [3](bench-3.txt)). [EARLY-EXIT](../early-exit/README.md) measured 31–35% before ADVERSARY was merged. The published form gained more from the merged build than the new one did. The saving therefore depends on the build, and the machine was busy in both cases. The EARLY-EXIT verdicts do not change: the corrected exit costs 1.25–1.53 times the default, and the small policy first is cheaper in only two histories.

The EARLY-EXIT stages still time the published form for full and legacy. The continuation learners score their own proposals and do not use this path. The sources as they were are [archived](previous/), and [frozen.py](../../scripts/frozen.py) finds them by digest for the audits.
