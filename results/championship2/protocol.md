# Championship II · review protocol

Freeze before the first match. Keep Championship I and its tag unchanged.
Use the [Clock Cup](../clock-cup/protocol.md) rules and the same ARENA weights,
CPU boundaries, per-seat overrun carry, task blocking, sample sizes and paired
95% intervals. Primary endpoint is Guided III against ARENA Guided at one CPU
second per move, 512 openings played both ways. A lower bound above 50% supports
a win here. Secondary clocks are 500, 250 and 100 ms with the same pairs and
25 ms with the first 256. Direct versus Direct uses all 512. No early stopping.
Sampling uses a new seed, prior panel and reflection exclusions plus the
existing reserve exclusion set. No reserved opening is used for assessment.
No claim of disjointness from all previous training games.

Direct III is DISCOVER full, using the autonomous mixed scorer and three-rule
filter from renewal, with its learned distinct-cell refinement. The binary
header identifies the original file format. The two input hashes must match
the autonomous paths in DISCOVER players.sha256. No solver-trained model or
neural component enters these players. The external network is an opponent.

Guided III and Champion III are new hybrids. Keep Championship I's respective
ordered evaluations and interior search. Mix the root policy with the new
Direct softmax (logit multiplier four) at 50% and 25% respectively. Take the
most visited eligible move, breaking ties by mean reward then original order.
Fallback to Direct when no eligible move was visited. No tuning after freeze.
Fixed simulations default to 100. Champion names a configuration, with no
claim about its eventual rank.

Secondary examinations use the same openings, both colours. Use the first
64 pairs for a historical round robin including the original three players,
192 pairs for random and conventional MCTS 30 through 10,000, and 512 pairs
for corresponding new versus original configurations. Report the published
6,705-position WDL benchmark separately. No training or model selection.
Report observed results for review only. Keep historical panels separate.
