# CAPABILITY-007C · The first later handoff did the most harm

**With the same local threshold, entry won 669 strategies, an opening-only handoff won 553, one handoff anywhere won 292 and repeated handoffs won 304.** Allowing the first switch later in the game accounted for the largest loss. Repeated switching after that made comparatively little difference.

[Protocol](protocol.md) · [Freeze](freeze.sha256) · [Full results](summary.txt) · [Preceding experiment](../realise/README.md) · [Replication](../handoff-replica/README.md)

Four fresh 600-board panels excluded the twelve earlier panels and the recorded training roots. Each board was tested in all six histories. Every method used the same entering player. Every intervention used the same frozen complementary column and classifier. Only permission to intervene and the threshold varied.

| Permission and calibration | Won | Entry wins kept | Gained | Lost | Beyond five | Score vs MCTS-100 |
|---|---:|---:|---:|---:|---:|---:|
| Entry | 669 | 669 | 0 | 0 | 0 | 39.16% |
| Opening only, local | 553 | 523 | 30 | 146 | 23 | 37.46% |
| Once anywhere, local | 292 | 206 | 86 | 463 | 61 | 30.61% |
| Repeated, local | 304 | 196 | 108 | 473 | 87 | 24.83% |
| Repeated, complete checks on local sample | 467 | 390 | 77 | 279 | 50 | 32.96% |
| Repeated, historical checks | 681 | 665 | 16 | 4 | 7 | 40.11% |
| Once anywhere, historical checks | 681 | 665 | 16 | 4 | 7 | 40.07% |

Among the 473 entry wins lost by the repeated local policy, 144 already failed with intervention confined to the opening. Another 310 passed that test but failed with one handoff anywhere. Just 19 passed both and failed under repeat. Across all boards the paired change from opening only to once was −261 (95% board interval −309 to −215). From once to repeat it was +12 (−8 to +33). A permitted switch can change which continuations an opponent can force. The counts do not measure the marginal effect of each switch along a fixed trajectory.

## Why the historical check matters

The local calibration set contained 11,244 entry wins among 83,235 eligible examples. Under repeated deployment the original threshold lost 153 of those and gained 8,617. The new threshold on the same sample lost 64 and gained 7,164. That primary intervention improved examination performance by 163 guarantees, still 202 below entry. A large net gain during calibration was misleading.

The secondary comparison calibrated on the historical training panel instead. That population was rich in existing complete strategies, with 4,001 entry wins among 4,608 cases. It gave nine gains and one loss in calibration. On examination the resulting repeated gate gained 12 net (paired 95% interval +3 to +22). It declined to intervene entirely in histories 1 and 3. Although it kept 665/669 entry wins, only 513/616 generation-100 wins remained. The sample mix, state at entry and size all changed, so enrichment alone cannot be credited for the difference.

Each method played 144,060 games with no search against MCTS-100. The repeated historical rule used the sixth move on 8,948 of 1,245,259 decisions. Its mean CPU per decision was 13.82 µs compared with 5.65 µs for entry. The score gain was 0.95 percentage points. This observation motivated a [separate replication](../handoff-replica/README.md) with the calibration rule fixed before testing.

## Reproduction

Use the retained masks, panels and lessons as described in [007B](../realise/README.md). Run `bash scripts/handoff.sh` into unused directories for the calibration and playing comparison. The optional `--fresh` mode replicates the original draw design and does not know about later studies. Check the recorded aggregate counts with `python3 scripts/handoff-audit.py`. No examination outcomes feed a training step.
