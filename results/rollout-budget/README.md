# CAPABILITY-006B · Where to spend a rollout

**The uncertainty scheduler scored 41.37% against MCTS-100 at the primary budget.** The previous learned gate scored 41.04% and random priority 40.47%. All three spent 248,977 rollouts each. These are online batches of concurrent games. The experiment measures allocation across games sharing a budget.

[Plan fixed before the ten new streams](protocol.md) · [Freeze](freeze.sha256) · [Audit output](summary.txt) · [Per-turn example](slots-232301.txt)

The uncertainty score ranks a proposed action more highly for investigation when Zero's execution forecast is closer to 0.5. That forecast learned from successful and failed continuations. This is a ranking heuristic. The [calibration results](../achievable/README.md) give reason to doubt the absolute probabilities. All schedulers use the same five frozen specialists, entering controller, rollout, alternative move and MCTS-100 opponent. They compute the same set of priority features. Only the allocation differs.

| Budget fraction | Rollouts per scheduler | Random | Prior learned gate | Execution uncertainty | Advantage over prior, pp |
|---|---:|---:|---:|---:|---:|
| 1/6 | 123,822 | 39.85% | 40.25% | 40.43% | +0.18 |
| **1/3** | **248,977** | **40.47%** | **41.04%** | **41.37%** | **+0.33** |
| 1/2 | 375,042 | 41.19% | 41.70% | 42.06% | +0.36 |

At each own turn, each scheduler gets the specified fraction of the smallest number of available disagreements across the three batches, rounded down. Different moves change the number of games still in progress. Taking the minimum keeps spending equal at every turn. The shared count couples the batches, so the resampling unit is the whole opponent stream. Each cell contains 288,120 games across six histories, ten new opponent streams, both colours and all 2,401 four-move opening sequences.

At one third, execution uncertainty led random priority by 0.91 percentage points and the previous gate by 0.33 points. The 95% paired opponent-stream bootstrap intervals were [+0.81, +1.00] and [+0.22, +0.45] points. Both differences were positive in all ten streams. The advantage against the previous gate varied across training histories, from −0.16 to +0.92 points. These intervals describe opponent randomness for the six fixed banks and the enumerated openings.

| One-third budget | Simulated plies | Moves changed | Decision CPU, µs |
|---|---:|---:|---:|
| Random | 3,480,219 | 72,706 | 10.49 |
| Previous gate | 3,404,580 | 75,575 | 10.23 |
| Execution uncertainty | 2,972,297 | 73,346 | 9.79 |

The uncertainty allocation required 12.7% fewer simulated plies than the previous gate. CPU measures include priority computation and sorting and exclude the MCTS opponent. Timings are descriptive, with concurrent local work. The results support using predictions to decide where to investigate. The corresponding [direct-policy test](../achievable/README.md) gave little evidence that the forecasts could replace those investigations.

Run `python3 scripts/rollout-budget-audit.py` to check the recorded equal budgets and recompute the scores. Use `scripts/rollout-budget.sh` to repeat the comparisons in unused directories. Never use a protected qualification population for scheduling.
