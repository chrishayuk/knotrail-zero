# CONTEXT-007 and PROVENANCE · What must survive an update?

**Summaries using 9.04% of the historical payload retained more original guarantees than full replay in all six independently evolving histories. They also acquired fewer guarantees on all four fresh panels.** This is evidence of a change in what survives learning. We have not established lossless compression of learning history.

## Historical access

Each student started with the same 183 guarantees in aggregate across six histories, each on 2,400 fresh boards. Entries below count history–board pairs. The unchanged player scored 19.66% against MCTS 100. The self-play run generated 6,400 new lessons in each branch over 100 generations. The matched run gave each branch A's exact new lessons. In both, branch A followed the same trajectory.

| Historical access | Matched wins | Matched kept | Own wins | Own kept | Own gains | Own losses | Own MCTS 100 |
|---|---:|---:|---:|---:|---:|---:|---:|
| A · full | 154 | 83 | 154 | 83 | 71 | 100 | 18.63% |
| B · half | 170 | 87 | 173 | 85 | 88 | 98 | **20.06%** |
| C · quarter | 190 | 82 | **215** | 93 | 122 | 90 | 18.90% |
| D · tenth | 175 | 87 | 157 | 85 | 72 | 98 | 19.90% |
| E · 1% | 187 | 78 | 190 | 77 | 113 | 106 | 18.40% |
| F · none | 163 | 87 | 152 | 78 | 74 | 105 | 19.63% |
| G · learned tenth | 181 | 88 | 183 | 89 | 94 | 94 | 17.49% |
| H · revisions only | 177 | 84 | 187 | 82 | 105 | 101 | 17.52% |
| I · summaries | 161 | **96** | 166 | **114** | 52 | 69 | 19.11% |

### Primary comparison

With independent self-play, I retained **62.3%** against A's **45.4%**. The paired difference was +31 guarantees (95% board bootstrap interval +16 to +47). Acquisition fell by 19 (−37 to −1), leaving a net difference of +12 (−12 to +35). Every panel showed both directions. Relative to D under the same historical storage cap, I retained 29 more and acquired 20 fewer.

| History | Entry | Kept by full replay | Kept by summaries | Difference |
|---|---:|---:|---:|---:|
| 101 | 16 | 8 | 9 | +1 |
| 102 | 27 | 13 | 16 | +3 |
| 103 | 34 | 16 | 21 | +5 |
| 1 | 34 | 6 | 17 | +11 |
| 2 | 32 | 19 | 28 | +9 |
| 3 | 40 | 21 | 23 | +2 |

With identical new lessons, I retained 13 more (0 to +26) and acquired six fewer (−23 to +10) than A. Five of six histories showed improved retention. In the independent condition, 98.7% of I's new lessons differed from A at the same sample index. Changing the future experience stream may amplify the effect. The two modes do not identify which particular new experiences caused it.

Full replay used 294,400 bytes of historical payload per player. Summaries used 26,624 bytes, saving **90.96%**. Mean CPU time for branch preparation rose from 12 to 40 ms. Matched updates took 80 ms against 41 ms for full replay. With self-play included the update costs were 567 and 550 ms respectively. Reduced historical storage has a computation cost.

The previously examined panels give a caution about transfer. Of 192 entry wins there, independent summaries kept 103 against 93 for full replay, but total wins finished at 163 against 190. At generations 10, 25, 50 and 100, I produced 180, 159, 182 and 163 wins. The corresponding full replay counts were 191, 196, 170 and 190. The direction of the total difference changed across panels and time. The study gives no evidence of steadily accumulating capabilities.

### Recovery, correction and discovery

* I corrected 52 failed strategies, 28 with an unchanged opening move. Of the 52, 43 had prior evidence in the historical screen and nine were absent. Full replay corrected 71, including 13 absent from that screen.
* In an exploratory comparison C reached 215 guarantees. Its +61 over A appeared on all four panels, interval +33 to +89. Of its 122 additions, 95 were recoveries and 27 were absent from the inventory. It lost 90 entry wins. The 25% rate needs a new prospective test before selection.
* F finished just two wins below A with independent self-play. Despite the similar counts, they disagreed on 130 guarantee identities. Matching totals cannot establish that historical evidence has become dispensable.
* G matched the entry total of 183 while losing 94 of the original wins. The error-based admission rule produced no clear advantage in playing strength.

## Controller identity

On 14,400 previously examined history–board pairs, 13,343 had multiple specialists offering the opening move. In 102 of those cases (0.76%), assigning different co-voters changed the eventual guarantee while preserving the opening move. With arbitrary controller assignments, 109 of all 14,400 showed an effect. This measures root sensitivity. It does not include all state-dependent effects deeper in a strategy.

The fixed-frame reference secured 1,022 wins. A hindsight override of the first outgoing controller could reach 1,069. Choosing again on every turn could reach 1,079 under the same co-voter restriction. Allowing any controller or reset raised the ceiling to 1,086. Each choice precedes the opponent's reply. The reference controller remains permitted. The oracle is an offline upper bound.

Across 500 updates and six histories, 95 of 37,719 distinct sampled board–controller inputs supplied an outcome difference. The joint rule changed 11,148 controller decisions during acquisition, with 17 local improvements and nine regressions measured under the then-current continuation. These are local interventions. The independent test below evaluates the full deployed strategies.

| Fresh direct player | Wins | Kept of 1,117 | Added | Lost | MCTS 100 |
|---|---:|---:|---:|---:|---:|
| Fixed frame | 1,117 | 1,117 | 0 | 0 | 47.34% |
| Clear controller | 1,118 | 1,087 | 31 | 30 | 47.35% |
| Carry previous | 1,117 | 1,115 | 2 | 2 | 47.40% |
| Learned co-voter | 1,108 | 1,096 | 12 | 21 | 47.09% |
| Learned keep or clear | 1,121 | 1,104 | 17 | 13 | 47.38% |
| Learned joint | 1,108 | 1,094 | 14 | 23 | 47.08% |
| Diagnostic subset | 1,114 | 1,113 | 1 | 4 | 47.32% |

All controller variants made identical opening moves. The joint learner did not beat reset (−10, interval −26 to +6) or carry (−9, −21 to +3). The compact subsets retained 0, 3, 1, 3, 3 and 0 specialist IDs in history order 101, 102, 103, 1, 2, 3. They preserved every spent guarantee status and changed five fresh statuses. State relevance is sparse and depends on the population. The strong reference players remain unchanged. A+B scored 40.02% and shared scores 47.51% in this stream.

## What changed at the historical boundary

Each history starts with one 104-term tied student from [SYMMETRY 015](../equivalence/README.md). Its 12,800 original self-play lessons contain 63 root visits each. An exact record needs two eight-byte bitboards and seven one-byte counts in legal move order. The encoder checks reconstruction against the original probabilities. All branches start from the same serialized policy within each history and use the same direct player implementation. The entry policy is a required common dependency. The experiment restricts the evidence available to updates, without deleting records or preventing the experiment runner from auditing them.

| Arm | Evidence available for revision | Historical payload per history |
|---|---|---:|
| A | All 12,800 records | 294,400 B |
| B | Uniform 50% | 147,200 B |
| C | Uniform 25% | 73,600 B |
| D | Uniform 10% | 29,440 B |
| E | Uniform 1% | 2,944 B |
| F | New lessons only | 0 B |
| G | Learned 10% admission | 29,440 B |
| H | Generation 25 and 50 policy revisions only | About 4,961 B |
| I | Consolidated weights from 32 chronological blocks | 26,624 B |

* A–E draw with replacement from nested prefixes of one shuffled history. F fills the same rehearsal slots from subsequent experience including the current batch.
* G fits a table of squared errors against historical visits, grouped by ply and the entry policy's confidence. It keeps one example of highest predicted error per shuffled group of ten. This tests one learned admission rule. It does not estimate long-run causal value directly.
* H uses the two earlier student policies to supply soft targets on newly encountered boards. The payload is their text size. Only these earlier revisions, the entry and subsequent lessons are needed for its updates.
* I takes 400 original lessons at a time, independently refits the same entry policy for two passes and retains only its 104 double-precision weights per block. Each update samples one summary and evaluates it on 64 boards drawn from subsequent experience. The term dictionary is the entry player's. This consumes 9.04% of the full historical budget. Both G and I access the full history once during preparation. The cap is on retained historical information after preparation.
* Bytes measure the historical payload, excluding the executable, entry, temporary compilation, allocator overhead and the common growing buffer of 6,400 subsequent lessons. This is a finite-horizon test of old-history access. It cannot establish bounded total memory growth.

Each of 100 generations adds 64 MCTS-64 lessons, draws 64 rehearsal targets, and applies two fitting passes with identical optimizer keys. The vocabulary stays fixed. Matched updates consume the full-history arm's actual new lessons, including visit distributions. Own updates run self-play again from the evolving player using the same random keys. Full-history policies matched exactly after every step. Costs are measured separately for constructing the representation and updating. The matched update time excludes producing the common stream. Counts and fitting passes are matched, while search trajectories, preparation cost and CPU time can differ.

## What the controller is allowed to change

The fixed frame chooses a canonical orientation once at the root. The next controller is carried separately from the frame. Only the controller may change in an intervention. The selected move at that decision is invariant. Later moves may change because the same selector sees a different controller. Reset clears specialist identity but retains the frame. Sticky initializes the controller from the reference and keeps it until it is empty. Learned routing uses a 192-row table indexed by the five-bit co-voter set and the reference's outgoing controller, including the empty case.

In each of 500 updates per history, the learner draws 12 previous student positions at ply 17 or later and plays one round with its current controller policy. It tries controllers at the start and, when available, at the next decision. Each canonical board and incoming controller contributes at most once per history. For each permitted outgoing controller it checks the evolving direct player against all legal replies, stopping at a refutation. It uses no theoretical game values. Success relative to the native outgoing controller increments or decrements a table cell. Counts are updated together after each batch. Ties favour the native choice when it is tied for best. Vote and discard restrict this same learned table at execution. They share its training history.

The compact control is separate. On the previously examined panels it tries every subset of the five controller IDs and maps omitted IDs to empty. It chooses the smallest subset preserving the complete vector of guarantee outcomes, breaking ties by mask order. This is a diagnostic minimum within this family on those boards. It says nothing about preserving every decision, execution trace or subsequent revision.

## Qualification and reproduction

[Protocol](protocol.md) · [Frozen manifest](freeze.sha256) · [Per-arm summary](summary.txt)

Six histories share four independent 600-board panels. Each board has a verified forced win. New keys were generated after freezing code, training outputs, compact masks and the canonical exclusion list of 8,879,143 positions. The exclusions cover the previous mask and panels, new self-play lesson boards and controller-training queries. This checks distinct roots up to reflection. It does not require disjoint continuation trees. All fresh keys are now spent. Each complete strategy is checked in both traversal orders. Match scores use 2,401 four-ply opening sequences, both colours, all six histories and one opponent randomness stream, worth 28,812 games per arm. Draws earn half a point.

Each examination row is a history–position pair. A win after an entry failure counts as a correction. Recoveries and observed discoveries are disjoint. The historical screen includes 896 local configurations, the two earlier student checkpoints, the entry, A+B, shared scores and the fixed frame. An acquisition absent from this screen might have occurred in unrecorded history. A win without an opening change indicates a continuation repair. Direct moves are zero-based digits in the order of the bit positions in [play.txt](play.txt). The summary compares student moves and guarantee sets against A, and controller variants against frame. Progress columns use memory generations 10/25/50/100 and corresponding routing steps 25/100/250/500. Each paired interval resamples boards within panels 4,000 times with all six histories together. These descriptive intervals exclude uncertainty from training new histories and do not correct for multiple comparisons.

Recompute the tables with `python3 scripts/context-access-audit.py results/context-access`. Replay into unused directories with `scripts/context-access.sh`, or use `--training-only` for the models and diagnostics. The replay requires the preceding equivalence scratch files and ACCUMULATE's historical inventory. It checks deterministic output separately from timing. The original histories remain in place.
