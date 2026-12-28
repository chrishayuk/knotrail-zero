# CONTINUE · Can Zero finish more of its winning strategies?

[Protocol](protocol.md) · [Qualification](sealed.txt) · [Column definitions](columns.md) · [Failure locations](failures.txt) · [Search pilot](curve.txt)

**The new continuation learner did not establish a direct-play improvement.** From 327 guarantees on two fresh panels it kept 309, lost 18 and gained 19. Uniform intermediate starts and random starts tied at 328. Clearing only the new intention also gave 328. The positive result was in guided match play, where one simulated continuation at disagreements raised points from 42.58% to 46.41% in a small paired pilot.

## Independent direct qualification

Each population has 600 distinct forced-win roots shared across six histories. Counts are history and position pairs. The two populations exclude each other, previously recorded roots and the recorded training examples, including reflections. Transient simulation states are not exhaustively excluded. Both independent streams were drawn after the [candidate freeze](freeze.sha256). The same local team and earlier histories were used. Two traversals with different move implementations and reply orders agreed on all 79,200 player verdicts. They share the learned selection code. This was local qualification without an external evaluator.

| Direct method | A | B | Total |
|---|---:|---:|---:|
| Original two-specialist selector | 142 | 159 | 301 |
| GENERALISE-1000 entry | 151 | 176 | 327 |
| Intermediate 250 | 149 | 177 | 326 |
| Intermediate 500 | 148 | 175 | 323 |
| Intermediate 750 | 148 | 177 | 325 |
| **Intermediate 1,000** | **152** | **176** | **328** |
| Random starts | 150 | 178 | 328 |
| Reverse curriculum | 150 | 174 | 324 |
| Remove both memories | 147 | 171 | 318 |
| Clear intention, keep last owner | 150 | 178 | 328 |
| Realised value alone in the correction | 154 | 179 | 333 |
| Perfect switching | 341 | 367 | 708 |

The primary method realised **44.6% and 48.0%** of switching potential. Retention of the original identities was **121/142 (85.2%) and 133/159 (83.6%)**. Neither population cleared 55% and 90%. Retention of the more recent GENERALISE entry identities was higher at 142/151 and 167/176. Only 305 of the 327 entry identities were held at every sampled checkpoint.

The 95% paired board bootstrap intervals for the primary change versus entry were −8 to +9 on both panels. Compared with random starts the intervals were −8 to +11 and −10 to +6. Compared with clearing the new intention they were −2 to +6 and −7 to +3. No separate stateless retraining was done. These are interventions on inference with the same weights. The 333 result removes the selector continuation score from the correction while keeping the intention predictions. Its small advantage needs replication.

The internal gate favoured intermediate starts, with 4,021 wins against 4,011 for random starts. Yet intermediate starts retained 309 of the 327 entry wins on the new populations while random starts retained 322. An equal total hides a meaningful difference in which capabilities survived.

Of 380 missed oracle opportunities on the new populations, 278 (73.2%) still had a viable opening. The continuation estimate averages over a sampled defence followed by selector play. A guarantee fails on a single refuting defence. The next controlled test should vary response coverage while holding starts, specialists and branch plies fixed. Compare a uniformly sampled defence, a rotating set of distinct replies and a search for a refutation on training boards only. Score the resulting selectors without search.
## Where the 827 previously missed strategies broke

For every GENERALISE failure where flexible switching could force a win, follow the actual direct policy and enumerate all legal defences breadth first. At each own decision, force the selected action, then allow perfect switching thereafter. Stop at the shallowest decision where at least one defence defeats all subsequent combinations. Check that a different proposed move still guarantees a win with perfect switching. Ties use the verifier's reply order. This is the earliest reachable loss of the option to win with this bank. A draw also refutes a guarantee.

| First failing own decision | Missed strategies | Of these, all agreed at opening | Changed owner at failure |
|---|---:|---:|---:|
| 1 | 205 | 0 | — |
| 2 | 227 | 153 | 83 |
| 3 | 161 | 102 | 59 |
| 4 | 116 | 76 | 47 |
| 5 | 58 | 46 | 29 |
| 6 | 34 | 24 | 17 |
| 7–9 | 26 | 21 | 12 |

Decision two was the largest single group. Another 395 strategies first broke at decision three or later. Of 622 later failures, 422 began with all five policies agreeing. The owner changed at the failing turn in 247 cases and stayed the same in 375. This alone does not implicate switching or persistence. Counts are among missed strategies and do not estimate failure rates conditional on reaching a turn. The diagnostic oracle supplies no training labels. [Failure ledger](failures.txt)
## How we taught continuation

The starting point is the [GENERALISE-1000 selector](../generalise/README.md) on each history's five original specialists. Those specialists and their computational templates remain frozen. A previous owner records which specialist backed the last decision. A new intention records which specialist the learner expects could finish the line, even if it proposed a different move at this turn. Both are reset on restart, and players have separate memories.

At a disagreement the direct selector adds two equally weighted learned scores to the existing action scores. One estimates expected self-play points for a proposal (draws count half). The other estimates the probability of winning after a uniformly sampled legal defence, with both players then using continued selection. It estimates success against that response distribution. Only independent verification establishes a guarantee against every defence.

Five additional estimates predict wins after a similar reply with a fixed specialist making the rest of the proposing side's decisions. On a contested turn, the highest prediction for the chosen move supplies the next intention. A new winner replaces the previous intention. Ties favour keeping it. Unanimous votes carry the intention unchanged. This last rule is fixed. The state represents one specialist ID, not a discovered plan language. The scores can learn to follow or disregard the intention through interactions with voting groups and active templates. Each predictor uses additive weights updated by online logistic regression with AdaGrad. Direct inference never generates a successor board.

The real-game target uses the chosen proposal. A continuation probe samples a disputed board and one of its proposals. It then samples either selector continuation or one of five fixed specialists. Truncated probes have no training target. We allocate plies to probes, so later starts permit more completed probes. Pooled across six histories, each arm spends 768,000 self-play plies and 2,304,000 continuation plies. All arms receive the same number of candidate trials and the same verification cap. Actual verification work and elapsed time can vary.

### Three matched starting schedules

Each update starts from random legal positions. Once at most half the self-play budget remains, new games can restart on an intermediate board from one of the last 512 eligible winning trajectories. The archive contains the winner's decisions after its first turn, including the final one, only where at least two such positions exist. No moves or controllers accompany those starts. Exploration samples uniformly from proposed moves on 20% of turns. A new game can use a finished game from the same update.

| Schedule | Restarts | Completed probes | Protected wins kept | All internal wins |
|---|---:|---:|---:|---:|
| Random only | 0 | 185,753 | 3,969 | 4,011 |
| Uniform intermediate | 50,396 | 209,152 | 3,952 | 4,021 |
| Reverse | 88,964 | 219,436 | 3,968 | 4,006 |

Reverse moves linearly from the final winner decision towards the earliest available intermediate one. The average distance from the finish, including the chosen turn, went from 1.05 winner decisions in the first 100 updates to 6.34 in the last 100. For uniform intermediate it was 3.68 and 3.79. The replay pool contains successes against the experienced opponent. They need not be complete strategies.

Every 50 updates each arm offers three correction scales (0.25, 0.75 and 1.5) on 768 training gates per history. Promotion requires at least 95% of the entry player's internal wins and a strict improvement in the ordered pair of total and retained wins. A bounded proof has 8,192 decision calls per root. Incomplete proofs do not count. The starting players had 3,992 internal wins. All six intermediate histories promoted a revision, compared with five random and four reverse. No sealed outcome participates in this process.

## Direct and guided play

[Match results](curve.txt) use the same 160 shuffled four-move opening sequences, both colours, six histories and common opponent streams (1,920 games per cap). The opponent runs conventional MCTS 100. The direct player is the final intermediate learner. The guided pilot uses flat Monte Carlo only at disagreements, cycling through distinct proposals starting with the direct favourite. Each rollout plays through to a terminal outcome. The opposing selector samples a random legal move on 20% of its turns. Each proposal starts with one pseudo-observation worth 0.60 for the favourite and 0.50 otherwise. At one rollout only the favourite is tested. A bad outcome can send the selector to an untested alternative.

| Rollout cap | Match points | Mean CPU µs per own decision |
|---:|---:|---:|
| 0 | 42.58% | 8.8 |
| 1 | 46.41% | 29.4 |
| 4 | 47.40% | 89.3 |
| 8 | 47.66% | 164.9 |
| 16 | 48.39% | 309.7 |
| 32 | 49.87% | 590.5 |
| 100 | 51.30% | 1,792.1 |

All six histories improved between caps 0 and 100. Two scored over 50% at cap 100. About 29% of decisions used rollouts at nonzero caps. Each guided simulation is expensive, and opening sequences are shared between histories. This pilot measures points at a fixed opponent budget. It cannot establish superiority at equal time or the number of complete strategies accessible through search. Compare within this table only, since the opening panel differs from the full GENERALISE match series.

## Research context

[Table 1 of Diversifying AI](https://arxiv.org/pdf/2308.09175) motivates the intermediate starts. [Targeted Search Control](https://arxiv.org/abs/2302.12359) examines training from other starting states. [AlphaZero](https://arxiv.org/pdf/1712.01815) motivates learning outcomes alongside action selection. The experiments here use Zero's own won games, a frozen dictionary, learned additive scores and a separate flat rollout pilot. They are not a replication of the chess experiments.

## Inspect and reproduce

From the repository root run

```sh
python3 scripts/continue-audit.py
cargo run --release --bin zero -- select --stage continue-play --seed 101 --moves 4342
```

The command defaults to zero simulations. It prints the move and the new memory for this player. Pass that integer as `--memory` on its next turn, after the opponent moves. Keep separate integers per side. The default at a new root is 5. Use `--budget 4` to try the guided player.

The [reproduction script](../../scripts/continue.sh) needs the original local work archives. The [auditor](../../scripts/continue-audit.py) checks the saved results without them. The three earlier Rust files extended here are [archived](previous/) for the GENERALISE manifest. The prior four tactical samples are now exposed diagnostics. Both new populations are spent.
