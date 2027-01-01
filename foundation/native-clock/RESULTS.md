# Foundation Championship 1 • Native ARENA clock extension

Completed the [registered protocol](PROTOCOL.md). Each entrant faces
native ARENA on both sides of the same 512 six-ply starts at each clock,
1,024 games per cell. The Foundation opening panel was reused. Draws
count half. Intervals are nominal paired-opening 95% intervals.

| CPU per move | Guided W/D/L | Guided score | UCT W/D/L | UCT score | Guided advantage, pp |
|---|---:|---:|---:|---:|---:|
| 100 ms | 450/64/510 | 47.07% | 397/54/573 | 41.41% | +5.66 |
| 250 ms | 478/68/478 | 50.00% | 398/59/567 | 41.75% | +8.25 |
| 500 ms | 507/71/446 | 52.98% | 419/64/541 | 44.04% | +8.94 |
| 1 second | 509/86/429 | **53.91%** | 427/61/536 | 44.68% | **+9.23** |

At the registered one-second endpoint Guided exceeded parity [51.93, 55.89]
and outscored UCT against this opponent [6.37, 12.09] pp. A bounded finding
for these implementations on this machine. Separate from the earlier Python
ARENA comparison. No update to historical titles, players, site or video.

Run `python3 foundation/native-clock/replay.py` from the Foundation checkout
to replay the 8,192 complete paths with an independently compiled referee
and recompute outcomes, CPU and simulation means and paired intervals.
[Full measurements](results.json) and [compressed originals](records.gz).
