# Which decision should Zero repair?

**The first different move was still winning in 85 of 172 failures.** On fresh positions, targeting that move nevertheless raised the guarantee count from 51 to 71, matching the total from targeting the first solver-confirmed error. The two repairs shared only 47 of those wins. Both weakened search-free play.

[Try the two-decision intervention](case.html) · [Read the protocol and follow-ups](protocol.md) · [Audit the results](../../scripts/repair-audit.py)

## One position that explains the problem

In the first training example from seed 101, the older player wins against every defence. The later policy loses after **6, 6, 6, 5**, with columns numbered from one. The first move still permits a forced win. Zero loses it on its second turn.

| Intervention | Verifier result |
|---|---|
| Restore the historical move on the initial board only | Refuted by 7, 7, 6, 6, 6, 1, 6, 1, 1, 1, 7, 5 |
| Restore the historical move on the second affected board only | Refuted by the original four plies |
| Restore both | Guaranteed win in 30 policy calls |
| Apply the learned repair without overrides | Guaranteed win in 41 policy calls |

The second affected board is on a different continuation. The viewer reruns these proofs, accepts any legal defence and shows the change in move scores. On the initial board, column 7's margin over column 6 moves from −0.406 to +1.092. The largest individual contribution to that shift comes from policy term 187. This is an illustration from rehearsal, selected after the study. The fresh evaluation below measures transfer.

## REPAIR-001 and 002 · Replication and localisation

Three independent training histories, seeds 101–103, started from the end of the earlier 100-generation long-window study. The original repair used seeds 1–3 with different experience budgets. We repeated the five-generation sleep procedure for another 500 generations. Step numbers below count additional generations. The first intervention was at step 100.

On 172 training failures, the first divergence and first exact error coincided 87 times. The error came one decision later 29 times and at least two later 56 times. The longest gap was 11 own decisions. The alternative **fragility** test asked when one current move followed by the old policy first allowed a refutation from a position the old policy could guarantee. This agreed with the solver's first error 110 times and preceded it 62 times. It measures dependence on a particular continuation policy. Only the separate diagnostic used an exact game solver.

### A minimum set of decisions

For each board, an override substitutes the historical direct action for the current one at that exact state. We constrained overrides to differing moves on the first witness, tested subsets in increasing cardinality and verified every defence. One override worked 96 times. **In the remaining 76 cases no subset on that line sufficed.**

We then allowed states on alternative lines. Every successful extension of a failed patch must change at least one still-unmodified decision on its refutation. Branching on those decisions in breadth-first order proves minimum cardinality within this class of overrides. It makes no claim about a minimum set of weights or arbitrary alternative moves.

| Minimum overrides across all replies | Failures |
|---|---:|
| 1 | 96 |
| 2 | 30 |
| 3 | 12 |
| 4 | 12 |
| 5–9 | 17 |
| 13, 18 or 22 | 3 |
| Unresolved | 2 |

The training pass stopped at four overrides, 512 sets or 4,096 calls per verification. It tested 1,499 sets and resolved 150 cases. After qualification a larger diagnostic resolved another 20. Two reached 100,000 trials each. These later results never entered learning. See [example branch certificates](branches-101.txt) and [extended search](extended-102.txt).

### Do these locations teach a stronger player?

Two fresh open panels each contained 300 forced wins. Each seed played each position directly against all legal defences. Counts pool 1,800 seed–position pairs per player. The rows share the same boards. Lost and added compare with the step-100 unmodified player. Playing scores use full four-ply openings in both colours on two independent opponent streams against conventional MCTS 100, 28,812 games per row. Draws count half.

| Step-100 proposal | Panel A | Panel B | Total | Lost | Added | Wins by seed | Direct score |
|---|---:|---:|---:|---:|---:|---|---:|
| Unchanged | 32 | 19 | 51 | 0 | 0 | 25, 9, 17 | 32.26% |
| Uniform earlier wins | 36 | 20 | 56 | 13 | 18 | 23, 13, 20 | 31.96% |
| Refuted starting board | 36 | 24 | 60 | 10 | 19 | 24, 10, 26 | 32.09% |
| Random own turn on witness | 33 | 23 | 56 | 17 | 22 | 19, 16, 21 | 31.63% |
| First divergent move | 43 | 28 | **71** | 10 | 30 | 25, 12, 34 | 30.60% |
| First fragile move | 41 | 32 | 73 | 16 | 38 | 27, 12, 34 | 30.97% |
| Minimum on one witness, fallback to divergence | 46 | 28 | 74 | 11 | 34 | 27, 15, 32 | 30.78% |
| Sample a member of a minimum set across defences | 40 | 29 | 69 | 13 | 31 | 26, 10, 33 | 31.02% |
| Solver diagnostic, first incorrect move | 39 | 32 | 71 | 17 | 37 | 28, 14, 29 | 31.24% |
| Quarter of the divergence update | 37 | 21 | 58 | 3 | 10 | 24, 12, 22 | 32.43% |

The divergence advantage over failed roots was positive in all three seeds, by 1, 2 and 8. Relative to unchanged it tied in one seed and gained in two. Seed 103 supplied 17 of the net 20. A clear ranking among the stronger targeting rules remains open. The minimum-set arms choose one location per failure before sampling. They do not fit the entire patch jointly. The across-defence arm fell back to divergence on the original 22 unresolved cases.

## REPAIR-003 and 004 · Collateral damage and consolidation

The starting policies guaranteed 73 wins. By step 100 they retained 36 of those and added 15. A full divergence update recovered 13 of the original losses and earned 17 other guarantees, while breaking three earlier wins and **seven of the 15 newer ones**. A quarter update kept 14 of the newer wins, sacrificing some immediate recovery. Its small match gain varied by seed.

The strict gate tried 25%, 50% and 100% updates, selecting the highest net improvement on a separate qualification pool subject to at most one loss per four gains. It could abstain and did so in all three initial trials. The quarter update was added after these internal abstentions and before fresh evaluation. It is an exploratory comparison.

## REPAIR-005 to 007 · Does repeated repair accumulate?

Each branch received identical recorded wake inputs. The slow player integrated five successive 1% updates then fitted the five saved batches at each sleep. At steps 100, 125, …, 500 the branch could also repair the slow player. Published changes fed into subsequent slow updates. The fast player alone generated games, so feedback into future self-play remains untested.

| Schedule | Guarantees at 100 / 200 / 300 / 400 / 500 | Held at all five checks | Starting wins kept at 500 / 73 | Later wins kept at 500 / 15 | Direct at 500 |
|---|---|---:|---:|---:|---:|
| Sleep alone | 51 / 55 / 51 / 49 / 49 | 17 | 26 | 6 | 36.25% |
| Uniform | 56 / 43 / 59 / 54 / 51 | 19 | 27 | 5 | 33.11% |
| First divergence | 71 / 55 / 63 / 49 / **69** | 23 | 35 | 6 | 32.35% |
| Quarter update | 58 / 51 / 58 / 54 / 52 | 17 | 29 | 6 | 36.11% |
| Strict gate | 51 / 55 / 55 / 54 / 50 | 17 | 25 | 8 | 36.29% |
| Learned priority | 71 / 55 / 54 / 62 / 62 | 21 | 33 | 4 | 32.39% |
| Triggered gate | 51 / 53 / 53 / 51 / 50 | 17 | 28 | 7 | 35.20% |

At 500, repeated divergence gained 31 guarantees relative to sleep alone and lost 11. Its match score fell in all three seeds relative to that control. Only 40 of its own 71 step-100 wins survived to 500, including 14 of the 30 additions made by the first repair. **The similar totals at 100 and 500 hide substantial turnover.** No branch demonstrated sustained accumulation.

The learned prioritiser estimates restoration rates in eight groups using previous private proposals, with smoothing and continued sampling of all groups. It did not beat unconditional divergence. The strict gate accepted 16 of 51 trials. Triggering on detected deterioration spent 9,600 probes versus 16,320 scheduled, a 41.2% reduction, accepting 13 of 30 attempts. Both finished with 50 guarantees. That is a saving in search probes only. Automatic triggering still incurs monitoring costs and its match score was lower.

The next comparison worth making is a joint update across every member of a verified repair set against sampling one member, with the same search budget. A qualification rule should independently track recent acquisitions and ordinary playing strength. The existing historical gate does not reliably predict either.

## Controls and reproduction

* Wake uses the [five-generation protocol](../consolidate/protocol.md) with 128 decisions × 64 simulations per generation. The unmodified branch reproduced every saved comparison snapshot through step 500 exactly. The historical bank uses only the first 12,800 input boards per seed, deduplicated up to reflection. It contains nontrivial old wins proved within 1,024 calls and new wins proved at step 100 with a refutation at start. Two slots out of four supply rehearsal, one supplies qualification and one an internal check. Qualifying roots overlapping the current training witnesses are excluded. Qualification is internal to the training history. The bank stays fixed after step 100 and therefore cannot explicitly protect still later discoveries.
* Every full proposal samples 320 positions with replacement, using 64 simulations each and five fits of 64. The frozen current player provides visits and values. Neither historical actions nor solver values are labels. Search and fit budgets match. Localisation, verification, blending and actual CPU differ. The across-defence search took 0.81–0.98 main-thread seconds per seed versus roughly 0.03–0.05 for a standard proposal and graph check. These are machine-specific observations.
* Autonomous runs never read diagnostic outputs. Qualification excluded 1,906,653 canonical keys including recorded wake positions, intervention targets, previous open samples and reflections. This applies to roots, not every internal search node. No sealed exams were opened. All 75,600 checks resolved and all refutations were replayed. Three training seeds and two panels limit generalisation. Timing and match probes cannot establish independent training replication beyond those seeds.
* Run `python3 scripts/repair-audit.py` for the saved records. To regenerate with local archives, run `WORK=work/repair-new OUT=results/repair-new bash scripts/repair.sh`. This needs the earlier long-window repositories, historical root exports and the consolidation archive at its original path. It writes separate private and published histories. The [viewer](case.html) is standalone. The native Arena app is unchanged.
* [Frozen protocol](protocol.md) · [Localisation](../../src/bin/zero/retain/consolidate/investigate/locate.rs) · [Solver diagnostic](../../src/bin/zero/retain/consolidate/investigate/diagnostic.rs) · [Longitudinal experiment](../../src/bin/zero/retain/consolidate/investigate/long.rs) · [Open positions](roots.txt) · [Proof outcomes and witnesses](proof.txt) · [Match counts](matches.txt)
