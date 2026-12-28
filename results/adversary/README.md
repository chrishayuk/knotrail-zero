# ADVERSARY · What can Zero actually finish?

[Diagnostic ledger](diagnosis.txt) · [Interventions](interventions.txt) · [Qualification protocol](protocol.md) · [New panels](sealed.txt) · [Rollout pilot](pilot.txt)

**At the 144 decisions where a theoretical win survived but the specialist bank lost its winning strategy, 319 of 323 proposed moves were theoretically winning. Only 158 preserved a win that the specialists could complete.** This is a selected failure population. The percentages measure the discrepancy at these decisions, not across ordinary play.

The new adversarial player did not beat the uniform control. Across two fresh populations the entry selector won 346, adversarial replay won 349 and uniform sampling won 354. All five specialists were frozen. Direct play used zero search.

## Before training · reconstructing the failure

We replayed the two previous CONTINUE panels with the exact final intermediate selector, including its memory. Each count is a (history, position) pair. Of 7,200 pairs, the direct selector won 328 and perfect switching could win 708. The 6,492 outside the bank's reach at the root are distinct from the 380 missed opportunities.

For each of the 6,872 failures follow one deterministic refutation. While the chosen move still admits a complete bank strategy, take the first reply defeating the deployed selector. Once a move closes the bank's route, take a reply that keeps the bank outside its winning region. Stop when the chosen move first loses the unrestricted theoretical win. An independent solver labels only this diagnostic. A guaranteed win must survive every legal defence. A draw is a refutation.

| Status on that line | Cases | Another proposed move was still theoretically winning at the first theoretical loss | No winning proposal at that point |
|---|---:|---:|---:|
| The bank could never force the root | 6,492 | 1,286 | 5,206 |
| Bank and theoretical win lost on the same turn | 236 | 236 | 0 |
| An earlier selection had already closed the bank's route | 144 | 4 | 140 |

Every last-column position had an independently verified winning legal alternative. In the 140 later failures, waiting for the theoretical mistake leaves the selector with no winning proposal. The opportunity for repair lies earlier. The timing is witness-dependent. The totals need not match a shortest-witness traversal on other populations.

### Comparing values at the first bank exit

Enumerate distinct proposed actions for the 380 reachable misses. Force each action, including the one originally chosen. Measure unrestricted legal continuation, perfect subsequent switching, and the unchanged direct selector thereafter with its updated controller state.

| Failure group | Proposals | Theoretically winning | Winnable by switching | Completed directly from here |
|---|---:|---:|---:|---:|
| Immediate theoretical loss | 513 | 266 | 253 | 184 |
| Earlier bank exit | 323 | 319 | 158 | 82 |
| Total | 836 | 585 | 411 | 266 |

The difference between 319 and 158 is **161 proposals** whose theoretical win needs later capabilities the bank cannot guarantee. Even among the 158 feasible proposals the current direct selector completed 82. Capacity and routing both matter. All actions in this table are proposed by at least one specialist. An action is counted once per state even when several specialists agree.

### Rechecking the 257 interventions

A local intervention substitutes a single proposal at the exact board and incoming controller state. It inherits the new proposal's outgoing memory. All other decisions follow the unchanged selector. Count each case with any successful substitute once.

| Group | Cases | Win from the corrected decision | Win from the original root |
|---|---:|---:|---:|
| Immediate theoretical loss | 236 | 177 | 61 |
| Earlier bank exit | 144 | 80 | 28 |
| Total | 380 | 257 (67.6%) | 89 (23.4%) |

The last column replays every legal defence from the original position. Other branches could still fail on 168 locally repaired cases. The 89 are successes with one selected intervention per root. They do not describe one jointly repaired player, and other witnesses might expose different repairs.

## ADVERSARY-001 through 008 · Learning

Use the [GENERALISE](../generalise/README.md) entry rule with its last-owner bonus. The prior intention experiment is retired. A logistic estimate of self-play points and a separate response estimate adjust each proposal's existing template and voting weights. Each uses AdaGrad. The challenger has separate weights on legal response features, learns from wins or draws against the evolving player, and is used only in training. It can choose any legal response. No tactical categories, solver answers, adjudication positions or switching-oracle labels enter the updates.

Each schedule ran 1,000 generations in each of six histories. Per arm this was 576,000 self-play plies, 2,304,000 probe plies and the same gate allowances. The first action is charged once per group. Groups can end early when a game finishes. Censored groups do not train the response target. Matching plies does not equalise CPU time, the number of trajectories or the amount of labelled data.

| Schedule | How the probe works | Training wins | New A | New B | Total |
|---|---|---:|---:|---:|---:|
| Entry | GENERALISE-1000 | 3,992 | 160 | 186 | 346 |
| Uniform | Draw as many replies as legal columns, with replacement | 4,001 | 164 | 190 | 354 |
| Cover | Try each immediate legal response once, learn mean success | 3,998 | 161 | 186 | 347 |
| History | Try the higher-risk half ranked by previous outcomes | 4,006 | 164 | 189 | 353 |
| Challenger | Also let the learned challenger choose 75% of later defensive moves | 4,000 | 166 | 187 | 353 |
| Worst | Try every immediate reply and require every line to win | 4,006 | 162 | 183 | 345 |
| Value | Use realised game points alone for the adjustment | 4,021 | 163 | 189 | 352 |
| Replay | Challenger, worst sampled outcome and bounded refutation replay | 4,000 | 162 | 187 | 349 |

Cover completed every immediate response in 29,572 probe groups versus 1,857 for uniform. Even complete first-response coverage follows a single continuation per reply. Worst is therefore a worst **observed** outcome. Replay stores up to 512 failed board, owner, proposed move and refuting reply tuples and revisits one about a third of the time. It re-simulates later decisions with the current policies. Of 25,240 replay requests, 3,217 led to wins against the remembered reply. The response and downstream policies can change, so this count is not a verified learning gain.

Each arm tries three update scales every 50 steps against complete historical training strategies (8,192 calls per root). An eligible revision retains at least 95% of the entry wins and improves total wins, breaking ties by retained wins. Only three of six replay histories promoted a revision. The deployed rules affect future self-play. Reported training wins use the internal gate repeatedly, so the external populations are the deciding comparison.

## ADVERSARY-009 · New direct qualification

We froze [rules, code and protocol](freeze.sha256) before drawing the [two streams](streams.txt). Both are now spent. Each of the 600 boards per population is shared across six histories. The exclusion list covers recorded inputs and reflected roots, not every transient simulation. Two local implementations with separate policy compilation, move generation and traversal agreed on 86,400 method verdicts. This is independent population testing with the same histories, without an outside evaluator.

| Replay endpoint | A | B |
|---|---:|---:|
| Wins at updates 250, 500, 750, 1,000 | 162, 163, 164, 162 | 185, 186, 185, 187 |
| Realised switching opportunity | 162/403 (40.2%) | 187/404 (46.3%) |
| Original SPECIALISE-100 retained | 125/163 (76.7%) | 145/171 (84.8%) |
| GENERALISE entry retained | 159/160 | 183/186 |
| Wins outside all five policies' union | 8 | 13 |
| Viable opening decisions | 343 | 350 |

The primary player kept 342 entry identities, lost four and gained seven. Neither population met both 55% realisation and 90% original retention. Of the 458 missed opportunities, 344 (75.1%) still had a feasible opening. The 95% paired bootstrap intervals for replay minus entry were −2 to +6 on A and −5 to +6 on B. Against uniform they were −7 to +3 and −9 to +3. We resampled boards 4,000 times within each panel, carrying their six histories together. No consistent advantage emerged.

## When is one rollout worthwhile?

A separate pilot used the final replay player against MCTS 100 on 160 shuffled four-move openings, both colours and six histories (1,920 games per method). At disagreements one rollout tests the direct favourite. After a loss it chooses the first other proposal. A gate learns the expected difference made by this intervention from paired self-play continuations. The threshold is the median score on separate calibration positions. The search-free imitation learns to predict the switch itself.

| Method | Decisions simulated | Match score | CPU µs per own move |
|---|---:|---:|---:|
| Direct | 0% | 40.65% | 5.98 |
| One rollout at every disagreement | 28.90% | 43.70% | 20.72 |
| Random half of disagreements | 14.72% | 41.88% | 13.63 |
| Learned gate | 15.39% | 42.47% | 13.61 |
| Search-free imitation | 0% | 39.66% | 6.05 |

The gate used about half the full intervention rate. Its 0.60 percentage point lead over the random gate is exploratory. The cost includes building pilot features for every method. Different entry players and opening streams preclude a direct comparison with the earlier CONTINUE pilot.

## Reproduction

Run `python3 scripts/adversary-audit.py` from the repository root. The [reproduction script](../../scripts/adversary.sh) requires the prior local archives and never draws another sealed population. The [CONTINUE audit](../../scripts/continue-audit.py) uses the preserved [earlier module](previous/mod.rs). The prior fresh CONTINUE roots are now historical diagnostic inputs.

In [sealed.txt](sealed.txt), method rows give population, history, method, switching and fixed potential, total wins, original and entry identities kept, wins outside the union, viable openings, wins shared with uniform and wins also held by entry and every replay checkpoint. Cluster rows contain six-history counts per board in the method order used by the audit, followed by switching potential, original and entry overlaps for replay, and the frequency of the tuple. Training ledgers record terminal proposals, finished lines, failed lines, full coverage, labelled groups, replay requests, wins against remembered replies, fallback samples and promotion counts. The pilot uses a separate stream and never changes the direct players.
