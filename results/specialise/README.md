# How much play is available in Zero's history?

[Interactive explorer](explorer.html) · [Protocol](protocol.md) · [Exported players](players/) · [Qualification ledger](sealed.txt) · [Earlier routing study](../route/README.md)

**The bank gained winning possibilities while the player lost wins.** On 600 newly held-out positions per seed, the ceiling for perfect selection among the retained specialists rose from 221 to 362 guaranteed wins between steps 100 and 500. The learned selector fell from 146 to 117. Of its original wins, 95 survived, 51 disappeared and 22 new ones appeared.

At step 500, choosing a single specialist perfectly for each root would have secured 251 wins. Allowing a different decision after each defence added **111**. The deployed selector realised **one** win outside the union of its specialists. It also missed 135 wins that at least one specialist could complete alone. There are two distinct problems to solve, choosing a reliable specialist and coordinating changes of specialist.

A guarantee requires victory against every legal defence. A count pools (training seed, position) identities. The same 600 roots recur in all six histories. The ceiling uses hindsight and search. Only the deployed players choose without search.

## SPECIALISE-002 · Oracle first

We began on the earlier open A/B panels. For each position we evaluated three decision rules.

1. Choose the best single fixed expert in each seed after seeing the full panel.
2. With hindsight, choose any one expert that wins the entire root. This counts the union of their guarantee sets.
3. At each decision allow any action proposed by an expert. A move succeeds only if it wins immediately or every legal reply leads to a successful continuation. A draw fails. Memoise by board and reselect after the defence.

| Bank and cohort | Best fixed per seed | Perfect choice at root | Perfect choice each turn | Extra from switching |
|---|---:|---:|---:|---:|
| Earlier handoff pair, 101–103 | 77 | 89 | 122 | 33 |
| Earlier handoff pair, 1–3 | 97 | 125 | 170 | 45 |
| 100 historical policies, 101–103 | 81 | 220 | **562** | 342 |
| 100 historical policies, 1–3 | 97 | 237 | **531** | 294 |

The two-policy bank uses exactly the experts in the earlier handoff. The 100-policy bank uses each consolidation published at steps 5, 10, …, 500 in the original histories. It contains different versions from the handoff pair. These comparisons do not isolate bank size. Within each row the **same** experts supply both ceilings.

Across the 100-policy banks, **141 of the 636 additional wins** from switching occurred where every expert agreed on the first move. The extra potential on these boards arises entirely later. A disagreement filter that rejects the entire root on first-move agreement misses those cases.

The [oracle ledger](oracle.txt) contains one row per seed, bank and position. Bit j of the hexadecimal mask indicates that expert j wins alone. For 100 policies, bit zero is step 5 and bit 99 is step 500. The two exceptional roots in seed 102 that exhausted 250,000 distinct states both failed on recheck with the higher limit. All 7,200 cases resolved. The solver is confined to evaluation. Its answers never enter training.

## SPECIALISE-001 · Historical strengths

The [profile ledger](profile.txt) covers all 600 published slow policies. The [explorer](explorer.html) connects each to complete wins. Each historical policy temporarily takes over from the final player for moves made at occupancies 0–11, 12–23 or 24–41. All other moves use the same final player. Each intervention plays both colours on 48 common four-ply openings against MCTS 64. The defensive measure is preserving a draw on 39 solved boards with an inferior option. The last measure is keeping a theoretical win on 354 such boards. No phase or tactical label enters training.

| Histories and steps | Opening points | Middle | Late | Draw preserved | Win preserved |
|---|---:|---:|---:|---:|---:|
| 101–103, 5–100 | 43.37% | 48.78% | 52.67% | 66.67% | 69.09% |
| 101–103, 405–500 | 46.95% | 50.46% | 53.17% | 63.46% | 68.78% |
| 1–3, 5–100 | 51.21% | 50.02% | 50.35% | 65.98% | 70.59% |
| 1–3, 405–500 | 49.51% | 48.42% | 49.69% | 65.64% | 69.27% |

Opening performance moved in opposite directions. There is no common ordering of historical ages by phase. These small, correlated match samples are descriptive. The maximum open guarantee count for any one checkpoint was 33, 19, 29, 26, 25 and 46 in seeds 101, 102, 103, 1, 2 and 3. The final policies held 19, 12, 18, 13, 18 and 39 respectively.

## SPECIALISE-004 · Storage and direct execution

Every policy in one slow history retains its predecessors' templates in the same order. The compiler checks this condition. The shared dictionary stores each compiled placement once and a dense table of weights, with zero for a term acquired after a policy's birth. At execution one expert index selects a weight column. The multi-expert vote operation used in the oracle is separate.

| Evenly spaced policies | Separate compiled KB | Shared compiled KB | Saving | Separate µs/move | Shared µs/move |
|---:|---:|---:|---:|---:|---:|
| 2 | 452.5 | 255.9 | 43.4% | 1.82 | 2.02 |
| 5 | 1,133.9 | 264.4 | 76.7% | 1.97 | 2.09 |
| 10 | 2,268.0 | 278.4 | 87.7% | 2.04 | 2.08 |
| 50 | 11,317.5 | 390.8 | 96.5% | 2.33 | 2.17 |
| 100 | 22,680.5 | 531.3 | **97.7%** | 2.67 | 2.24 |

Means across six histories, decimal KB, always including the same final vocabulary. An extra column costs about 2.81 KB at the mean 351.2 templates. New templates also cost space. At 100 policies the text representation averaged 627 KB versus 2,018 KB separately. These measurements cover the deployed representation. Knotrail history, allocator slack, selector fitting and training caches are outside this comparison. Training additionally compiles the small bank separately for MCTS.

For each size, we checked 12,800 recorded inputs per seed, cycling through expert indices, four passes in alternating order. All 384,000 input assignments matched ordinary compilation. CPU measurements include column selection by index, excluding the cost of learning or running a router. Concurrent machine load varied. The smaller two-player study used a different pair and compiler.

## SPECIALISE-003, 005 and 006 · Prospective learning

Twelve new trajectories used the original six starting histories. Both branches reproduced their respective archived policies at step 25 before changing guidance. Each step uses 128 newly searched self-play decisions with 64 simulations, the same replay budget and the earlier five-step consolidation schedule. A selector chooses the prior for each real move. That prior guides the entire search, with the fast learner supplying values. The resulting experience trains future generations. Across the new runs that is 768,000 self-play decisions.

The bank contains the initial policy, checkpoints 100, 200 and 300 as they become available, and the current 25-step publication, avoiding duplicate dates. Each old column stays frozen. The initial policy is the trained player at the start of this study. Step 500 stores five specialists.

Every 25 steps, sample 1,024 distinct historical self-play roots, deduplicated up to reflection. For each expert, follow all legal defences for at most 1,024 calls per root. Keep only proved, multi-decision trees with disagreements. At those disagreements credit every expert matching the successful action. Each useful root carries one unit of training weight, divided among its winning proofs and distinct disagreements. The learner sees only contributed actions, rules and terminal results. It never sees an unconstrained solution, tactical category or exam answer.

The learner fits a depth-three decision tree using occupancy thresholds and activation of existing templates on legal moves. It optimises local agreement with successful proofs. Switching may invalidate the proof that supplied the next action. **Only 32 of 1,024 sampled roots were useful on average**, with a range of 9–61 across the 120 learned updates. These labels provide little evidence for learning a complete switching strategy.

The phase branch spends the same effort fitting a tree, then uses equal-length phases, oldest first, for play and guidance. The existing sleep branch used fast-guided self-play at the same search budget. It did not pay the new selector fitting cost. For additional controls we changed only inference in the learned bank. The random control uses one reproducible assignment by board. The midpoint uses the first player before 21 stones and the latest thereafter.

| Search-free score against MCTS 100 | 101–103 step 100 | Step 500 | 1–3 step 100 | Step 500 |
|---|---:|---:|---:|---:|
| Learned selector | 35.83% | 35.04% | 41.13% | 40.04% |
| Same bank, first | 35.60% | 35.60% | 39.95% | 39.95% |
| Same bank, latest | 36.39% | 34.08% | 40.85% | 38.74% |
| Same bank, equal phases | 35.50% | 35.01% | 39.25% | 39.12% |
| Same bank, midpoint | 35.50% | 34.81% | 39.25% | 38.64% |
| Same bank, random | 35.85% | 34.84% | 40.20% | 39.85% |
| Trained with fixed phases | 35.18% | 34.38% | 39.54% | 39.87% |
| Original sleep | 32.19% | 35.65% | 38.77% | 36.55% |

Each cohort score covers all 2,401 four-move sequences, both colours, one common opponent stream, three histories, 14,406 games. A draw earns half a point. The learned player lost points in four of six histories. Small differences against simpler controls need more streams. The [match ledger](matches.txt) includes direct CPU time.

## SPECIALISE-007 and 008 · Fresh qualification

The [frozen manifest](freeze.sha256) preceded the [new stream](stream.txt). We drew 600 forced-win roots, excluding recorded self-play inputs, prior open examination panels, earlier intervention boards, the previous reserved candidate population and reflections. The previous reserved stream was regenerated only to exclude its positions. The exclusions concern recorded inputs, without claiming that every transient search or proof node is disjoint.

The standard proof and a separate reverse-order traversal agreed on all 144,000 deployed-policy verdicts. The second implementation recomputes legal transitions, terminal outcomes and moves with separately compiled specialist policies. It uses the same selector. The two diagnostic ceilings use the restricted solver. This is local qualification on independently held-out data, without an external evaluator. Only aggregates are published. This stream is now used.

| Held-out guarantees | 100 | 200 | 300 | 400 | 500 |
|---|---:|---:|---:|---:|---:|
| 101–103, learned | 61 | 55 | 54 | 53 | 50 |
| Perfect whole expert | 75 | 86 | 99 | 110 | 105 |
| Perfect per decision | 89 | 113 | 141 | 162 | 154 |
| 1–3, learned | 85 | 81 | 75 | 76 | 67 |
| Perfect whole expert | 117 | 134 | 139 | 146 | 146 |
| Perfect per decision | 132 | 169 | 187 | 202 | 208 |

| Step-500 selector | Kept from step 100 | Lost | Acquired | Held at all five dates | Wins outside single-expert union |
|---|---:|---:|---:|---:|---:|
| 101–103 | 39/61 (63.9%) | 22 | 11 | 32 | 0 |
| 1–3 | 56/85 (65.9%) | 29 | 11 | 43 | 1 |

The step-500 first specialist alone secured 64 and 97, the latest secured 54 and 66, equal phases secured 56 and 74, and random routing secured 46 and 61. The separately trained phase branch secured 43 and 68. The existing sleep baseline secured 53 and 43. These totals cannot substitute for comparing identities.

The [audit](../../scripts/specialise-audit.py) verifies that both step-100 weight columns, their ordered templates and their indices survive in the step-500 bank. The earlier selector can therefore execute unchanged on that bank. All 51 lost guarantees remain achievable by reinstating the old selection behaviour. This does not establish that reinstatement preserves the 22 new wins. Gains in the oracle ceiling partly follow from retaining old options by construction. The bank also replaces the newest specialist after step 300.

**The cumulative learning criteria failed in both cohorts.** A useful next experiment would test a proposed change to the selector by replaying every defence on protected training roots while keeping all specialists fixed. Compare that to the current decision-level imitation at the same proof budget. Reserve another independent population for any new qualification.

## Inspect or reproduce

From the repository root the frozen ledgers and individual players work without the training archives.

```sh
# SELECT archived three earlier Rust sources and verifies both manifests.
python3 scripts/select-audit.py
python3 scripts/specialise-audit.py
python3 scripts/specialise-view.py
cargo run --release --bin zero -- specialise --stage play --seed 101 --step 500 --moves 4342
```

The [open runner](../../scripts/specialise.sh) uses the earlier local Knotrail histories and fresh output directories. It deliberately omits qualification. The [open proof ledger](proof.txt) follows [A/B root order](../repair/roots.txt). The [open ceilings](ceiling.txt) describe the new prospective banks. The [usage ledger](usage.txt) counts selections at open roots only. Files named teacher contain the learned selector. Files named phase contain the independently phase-guided players. The deployed files need no board tables, oracle or external solver.
