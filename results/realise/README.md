# CAPABILITY-007B · What can a sixth specialist actually add?

**The complementary column produced 95 guarantees outside the reach of the frozen five. It cost 421 of the 649 guarantees that entry already had.** It is a research branch only. The deployed five-way selector is unchanged.

[Protocol](protocol.md) · [Freeze](freeze.sha256) · [Full results](summary.txt) · [Exclusions and draws](draws.txt) · [Handoff experiment](../handoff/README.md)

## Separate additional choices from additional wins

All three sixth columns reuse the longest historical dictionary. The ordinary column was fitted to unrestricted MCTS choices. The complementary one favoured legal moves absent from the five. The random control learned random legal targets. Each can intervene only with a move absent from all five original specialists. Its own selector learned from pairs of continuations where only one strategy survived every legal defence. The original five and all three alternative columns stayed frozen throughout this follow-up.

The four independent 600-board panels exclude all eight panels from the first study and all 480,000 recorded fitting and calibration positions, allowing overlap across histories before canonical deduplication. The same six histories play each board. Direct verification faces every legal defence. The larger bank's perfect-switching counts use hindsight and belong only to the external assessment.

| Method | Available with ideal switching | Direct guarantees | Entry wins kept | Gained | Lost | Beyond five | Direct vs MCTS-100 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Entry | 1,494 | 649 | 649 | 0 | 0 | 0 | 39.40% |
| Ordinary | 3,155 | 470 | 430 | 40 | 219 | 30 | 34.70% |
| Complementary | 3,469 | 343 | 228 | 115 | 421 | 95 | 24.94% |
| Random target | 2,698 | 268 | 239 | 29 | 410 | 25 | 29.52% |

The complementary column increased what was available under perfect switching by 1,975. Just 95 of those additional possibilities were realised (4.8%). Another 20 gains were possible even with the original five. Direct guarantees declined in all six histories. The net change of −306 had a 95% paired board-resampling interval of −367 to −242.

Each direct playing score covers 144,060 games with independent opponent streams, both colours and all four-move opening sequences. The complementary gate intervened on 163,665 of 933,924 own turns. It averaged 15.76 µs per decision versus 4.79 µs on entry. This experimental implementation evaluates overlapping template sets multiple times. The scores are independent of the time taken.

## Why the guard failed

The calibration test forced one new move at a known position, then returned to entry. The primary gate gained 7,771 local wins and lost 107 of 11,244 protected ones on those positions. The policy used in play could intervene again later, after an opponent reply and on branches that the first test never needed to visit. The calibration sample was also drawn from a different distribution. The test gave no protection guarantee for a complete strategy.

At a raw logit cutoff of zero the complementary player fell to 200 guarantees and 15.99% against MCTS-100. The calibrated gate reduced the damage substantially, and still left the player weaker than entry. The [next experiment](../handoff/README.md) separates an opening-only change, one intervention anywhere and repeated deployment.

Run `python3 scripts/realise-audit.py` to recalculate the tables. `scripts/realise.sh` reconstructs the fit and matches using the earlier CAPABILITY data. Passing `--fresh` spends new evaluation populations. The four existing streams have already been used.
