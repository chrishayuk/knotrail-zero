# SELECT · Can the same five specialists play better?

[Try four complete strategies](case.html) · [Protocol](protocol.md) · [Historical results](historical.txt) · [Fresh qualification](fresh.txt) · [Prior experiment](../specialise/README.md)

**Yes, compared with the selector that came with the step-500 bank.** Training just the selector raised guaranteed wins from 117 to 145 on the earlier benchmark and from 182 to 214 on fresh roots. Direct match points rose from 37.54% to 39.01%. The joint target remains open. The new player fell one win short of the old step-100 total on the earlier panel and two wins short of realising 55% on the fresh panel.

The five specialist policies, template identities and weights remained fixed within each of six training histories. A count is a (history, position) pair. Each panel has 600 different forced-win roots shared across all six histories. A guarantee means the deployed player wins against every legal defence. Its move function never plays a successor, asks a solver or searches. The oracle and verifier run separately.

| Endpoint | Historical target | Historical result | Fresh result |
|---|---:|---:|---:|
| Earlier selector, step 100 | | 146 | 182 |
| Prior selector, step 500 | | 117 | 182 |
| Perfect choice once per root | | 251 | 300 |
| Perfect choice each turn | | 362 | 392 |
| New selector after 500 updates | ≥200 | 145 | 214 |
| Fraction of switching ceiling | ≥55% | 40.1% | 54.6% |
| Earlier identities retained | ≥90% | 123/146 (84.2%) | 164/182 (90.1%) |
| Lost / added relative to step 100 | | 23 / 22 | 18 / 50 |
| Wins outside the union of all five specialists | | 6 | 8 |

On fresh roots, the two earlier selectors both had 182 wins, with only 143 in common. The new player retained 150 of the **later** 182 and added 64 relative to that player. It needed 216 total wins for 55%. The minimum count for 90% retention was 164. One more loss would have missed it.

## SELECT-001 · What changed when we added three choices?

The earlier selector refers to two fixed specialist IDs. They keep their indices, templates and weights in the larger bank. Later templates cannot change the earlier selector's tests. This makes one direction of the swap exact.

| Historical replay | Earlier wins kept | Lost | Added | Total |
|---|---:|---:|---:|---:|
| Earlier bank and selector | 146 | 0 | 0 | 146 |
| Five specialists, earlier selector | 146 | 0 | 0 | 146 |
| Later tests, fall back to earlier selector for new IDs | 135 | 11 | 6 | 141 |
| Only allow later choices of new IDs, otherwise use earlier selector | 100 | 46 | 15 | 115 |
| Five specialists, later selector | 95 | 51 | 22 | 117 |

The reverse swap cannot run literally. The later tree addresses unavailable policies and, in some histories, tests newer templates. The interventions above keep the later test vocabulary. Redirecting missing IDs to specialist 0 gave 155 wins, keeping 123. Redirecting to specialist 1 gave 138, keeping 127. This sensitivity rules out a unique numerical decomposition of drift and competition.

On one refuting line for each of the 51 losses, 43 first changed moves came from a newer specialist. In 37 cases the first changed move came after the opening decision. The fallback intervention recovered 40 of the 51 lost roots against **all** replies. It still lost 11. These are intervention effects on a particular selector. The first differing action need not be the first losing action. See the [swap table](swap.txt) and [witness classifications](loss.txt).

## SELECT-002 through 007 · What the selector learned

Each generation plays 48 episodes from random legal starts for up to 16 further plies. Both sides use the deployed selector, with a random legal move one time in five. Each side maintains its own previous specialist. Exploration clears that side's controller. These games are generated afresh as learning proceeds.

At a disagreement, try each proposed first move, then commit to **one fixed specialist** for all later own turns. Repeat for up to five possible continuations. A proposal is acceptable if one continuation wins against all replies within 512 decision calls. A negative requires every tested specialist to be refuted. An unresolved proposal alone supplies no negative. This deliberately conservative evidence can miss successful multi-switch continuations. The training loop never receives perfect-switching oracle labels or solver-derived correct moves.

| Selection from the same self-play pool | Uniform | Disagreement-directed |
|---|---:|---:|
| Sampled roots | 192,000 | 192,000 |
| At least one verified acceptable choice | 7,900 | 23,233 |
| Both acceptable and refuted choices | 5,886 | 17,387 |
| Verification calls charged separately | 40,099,129 | 118,029,118 |
| Useful contrasts per million calls | 146.8 | 147.3 |

Uniform probes skip verification when all experts agree. Both methods pay for the same games and proposal scan. Shared probes were evaluated once and charged to both arms in this comparison. Targeting gave 2.95 times as many useful contrasts for 2.94 times as many calls. Of the 23,233 directed positives, 4,322 permitted several moves, 19,246 came after an earlier agreement in the episode, and 16,639 after an agreement on the same side. A later disagreement in the same episode does not establish that the earlier decision caused it.

The selector assigns scores to proposals using the group of experts supporting the move and the existing templates active at that move from both perspectives. Pairwise logistic updates with AdaGrad reward acceptable proposals over refuted ones. Each learned weight applies across positions. No new template or specialist is acquired. This is a new scoring computation in the selector. It has 32 group slots and two coefficients per existing template.

Every 25 steps, recheck 18 combinations of two bonuses. One favours the step-100 selector's proposal. The other favours a proposal backed by the previous specialist. If a winning proposal has multiple supporters, retain the previous controller if possible, then prefer the earlier selector's controller, then the lowest available ID. The earlier selector breaks score ties. The first decision starts without a previous controller.

Qualification uses 768 separate historical self-play roots per seed, enriched for nontrivial wins by at least one policy. Their reflected roots are excluded from fitting. The reference is rechecked with up to five million calls. Candidates have 8,192 calls per root, with unfinished proofs counting as unverified. To replace the incumbent a candidate must preserve at least 95% of protected training guarantees and improve the pair (total, retained) in that order. A revision can survive many updates. The six final players came from updates 250, 400, 475, 400, 300 and 350 respectively, in seed order 101, 102, 103, 1, 2, 3.

The winning revisions kept **3,593/3,713** protected training guarantees (96.8%). The fall to 84.2% and 90.1% externally shows that internal qualification was optimistic. The protected panel is reused throughout training and is easier to win than the examination populations.

## SELECT-008 · Does the player keep getting better?

| New training step | Historical wins | Original identities still held | Fresh wins | Original identities still held |
|---|---:|---:|---:|---:|
| 100 | 147 | 129 | 197 | 160 |
| 200 | 150 | 131 | 201 | 165 |
| 300 | 148 | 126 | 201 | 158 |
| 400 | 144 | 123 | 213 | 164 |
| 500 | 145 | 123 | 214 | 164 |

Only 116 historical and 149 fresh original identities were held at every sampled date. No checks were made between dates. The trajectories give mixed evidence for accumulation. On the historical panel the untrained step-100 selector remained a strong control throughout.

| Final method | Historical | Fresh | Search-free vs MCTS 100 |
|---|---:|---:|---:|
| Earlier selector | 146 | 182 | 38.48% |
| Prior step-500 selector | 117 | 182 | 37.54% |
| Uniform, acceptable sets | 141 | 188 | 38.61% |
| Directed, first verified move only | 141 | 188 | 38.36% |
| Directed, acceptable sets | 139 | 189 | 38.31% |
| Qualified fit, previous-controller bonus removed | 151 | 210 | 38.96% |
| Qualified fit, earlier-selector bonus removed | 147 | 193 | 38.49% |
| **Deployed qualified selector** | **145** | **214** | **39.01%** |

The first-verified control takes the lowest numbered acceptable move. The first three learned controls use the same games generated by the deployed arm and their unqualified final updates. The last two ablations remove one bonus from the selected revision without retraining. Set learning alone showed little advantage here. Carrying control helped on fresh roots and hurt on the historical ones. The earlier-selector bonus did more to protect fresh performance. Only the qualified arm drove self-play.

The [match ledger](matches.txt) covers all 2,401 four-move sequences in both colours under the same opponent stream, or 28,812 games per method. Draws earn half a point. Earlier results reproduced exactly. The two cohorts improved from 35.04% and 40.04% to 36.45% and 41.57%. A direct decision now evaluates all five proposals and costs an average 6.55 µs versus 3.38 µs for the prior selector. These are matched simulation budgets for the opponent, with no equal-time claim. The stream was reused and is separate from the new holdout.

## SELECT-009 · Independent population and replay

We froze the [protocol](protocol.md), code and rules in the [manifest](freeze.sha256) before drawing the [new stream](stream.txt). We excluded the historical 600, prior reserved candidates, earlier open panels, recorded training inputs and selector probes, including reflections. This checks recorded positions. It cannot rule out overlap with every transient node visited during search or verification. Both examination populations have now been used. The fresh evaluation was local, with no external evaluator.

A second verifier used separately compiled policies, separate landing and terminal checks, and reversed the order of defensive replies. Both implementations used the same learned templates and tracked the previous controller in the position key. All 43,200 distinct deployment checks per panel agreed (12 method and date combinations × 600 positions × six histories). The perfect switching calculation is a separate diagnostic. The fresh ledger contains aggregate counts only.

The [offline viewer](case.html) uses four open examples. Try seed 103, B267. All five specialists choose column 1 first. Each specialist and both previous selectors can be defeated. The qualified selector covers every legal defence by combining their later decisions. The viewer checks all 32 policy and position pairs and replays the refutations.

From the repository root run

```sh
python3 scripts/select-audit.py
# The audit reads three archived SELECT sources extended by GENERALISE.
node scripts/select-case.js
cargo run --release --bin zero -- select --stage play --seed 101 --moves 4342
```

The last command uses the [saved rules](rules/) and the original [specialists](../specialise/players/). It chooses column 4 with specialist 1. On subsequent turns pass the previous specialist for that side as `--owner 1` or the corresponding index from 0 to 4. Omit it on the first turn. Use `--step` for multiples of 25 through 500 and `--method` for guard, uniform, single, set, reset, unanchored, old or now.

[Training script](../../scripts/select.sh) requires the original training archives. Two deterministic runs reproduced the training ledgers, probed positions, promotion decisions and all 480 rule files. The audit checks both manifests using [archived sources](previous/) for the three Rust files extended since SPECIALISE.
