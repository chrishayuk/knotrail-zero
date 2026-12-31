# Learning tactical proofs

**Two new compositions won positions the frozen scorer loses.** The competitive test remained inconclusive. The strongest limitation was on board 401, where a forcing strategy cannot even get started in the way the teacher needs.

[Challenge both strategies and inspect 401](Proof.html) · [Execute the notebook](Tactical.ipynb) · [Protocol](PLAN.md) · [Results](results/summary.json) · [Checks](results/verification.json) · [Reproduction](RUN.md)

## Two independent uses of shorter arguments

On board **7,288** the incumbent selects column 6, a loss. History 5 combined a forcing link and a shorter finishing argument to select column 1. If the opponent blocks in column 1, Zero plays 3. Block in 2 and Zero plays 6, creating two ways to finish. Independent replay of the actual committed policy verifies six victories in three plies, six in five and seven in seven. All 19 legal lines end in a win.

| Board | History | Application edge | Withdrawn | Historical replay | Evidence |
|---|---:|---:|---|---|---|
| 7,288 | 5 | 10027194 | 6 loses | 1 wins | All 19 lines verified |
| 2,100 | 4 | 10027116 | 2 loses | 7 wins | All 19 lines verified |
| 5,520 | 0 | 10026941 | 3 loses | 5 wins | Solver grades, veto only |

Moves are displayed from one. Board and history indices start at zero. These are selected examples from the fresh tactical panel. The edits change a single grant on a disposable branch. After each edit, Learn invalidated the previous standing and the test harness gave the new revision private experimental execution authority. The forest, fallback, plan and all other applications matched. Reopening the original pin recovered its exact graph export and choice. Historical inspection grants no production authority.

For the first two examples, the complete five-address expression was absent from every extracted argument and attack suffix **in the acquiring history**. Both component patterns were present. Another history contained the longer pattern in each case. This is new composition within a fit, with no evidence of global novelty. For the third example, the opponent can punish column 3 by playing 5, demanding a block in 5 and then playing 3 to fork. Removing that option lets the existing scorer choose 5. The veto itself cannot prove its replacement wins.

## What runs

**PROOF-001 to 003.** Reuse 18,432 previous autonomous training observations across six histories. Explore threats during training from both sides. Each proposal must rule out an immediate opposing win and create either a double finish or exactly one threat followed by another valid step after its compulsory block. Any other reply loses immediately. We extracted 3,299 constructive and 34,607 refutational paths, including multiple alternatives on the same root. They come from 4,373 training observations. Maximal depth is eleven plies including the eventual finish, measured from the first attack. The complete language here means this restricted forcing grammar with the original safety masks.

**PROOF-004 and 005.** Express each chain as relative columns, equate horizontal reflections and count distinct six-stone origins. Give each selector 96 positive and 96 negative applications. Frequency uses origin count. Random samples the same vocabulary. Priority favours proofs implicating the actual incumbent on a training board. First priority requires proof on both sides, which never occurred. Then use evidence of a refutation or disagreement with the fixed training search on eligible cases, with frequency breaking ties. The short ablation drops tactics beyond five attack plies without refilling the budget.

The exploratory composition arm adds 96 applications per history. It binds frequent initial links to independently recurring suffixes that fit within seven columns. This arm has a larger budget. The model graph stores a role, relative block and next address, shared suffix edges and independent execution grants. Build 5 needs 860 distinct step nodes for 2,049 step references. The terminal double is a shared operator. Core and Learn supply persistence, history, ancestry and private permissions. The extraction algorithm, grammar, joins, costs, choice policy and interpretation are Zero experiments inspired by Learn's proof research. There is no claim that the arithmetic learner itself discovered game rules.

**PROOF-006 and 007.** Every application compiles to fixed landing addresses and line predicates. Each deadline checks its preassigned support and block requirements against the current board. Inference tests all translated clauses including alternatives represented by explicit negative templates. It has no board expansion, recursive minimax, simulation, opponent selection or solver call. It does perform multi-step tactical reasoning in compiled form. A commitment carries the remaining column sequence, consumes an expected block, and releases on a deviation. Immediate wins take priority for every arm. If no construction applies, a proven losing incumbent can be replaced by the highest-scored admitted unrefuted move. If every alternative is excluded the incumbent remains.

## Opportunity before selection

On the new 8,192 positions we compared actual frozen choices before asking the external solver for outcome grades. The post-freeze exhaustive grammar check found **146** provable incumbent defeats. In **129**, every move lost. Only 17 had a better move. The constructive grammar found eight missed wins. No position combined both kinds of proof. The total ceiling for strictly better actions from these proofs, even with perfect replacement choice, was **25 of 8,192**. On 5,946 earlier Direct turns against ARENA the corresponding counts were 56 defeats, two avoidable, two constructive opportunities and zero overlap. These are exposed diagnostics.

| Arm | Changed choices | Improved | Of which new winning choices | Worse |
|---|---:|---:|---:|---:|
| Constructive | 150.67 | 4.17 | 4.17 | 0 |
| Refutation | 35.00 | 3.83 | 2.67 | 0 |
| Priority combined | 185.67 | 8.00 | 6.83 | 0 |
| Short only | 156.50 | 6.50 | 5.33 | 0 |
| Frequency | 196.33 | 11.83 | 9.00 | 0 |
| Random | 201.67 | 2.17 | 1.83 | 0 |
| Priority plus composition | 188.83 | 8.33 | 7.17 | 0 |

Six-fit means on the same positions. All admitted changes have a positive certificate for the selected move or a negative certificate for the incumbent. Consequently an exact win/draw/loss downgrade would indicate a correctness defect. This protection concerns the immediate perfect-play grade only. Frequency beat priority on this metric in all six histories. Counting refutations can prioritise failures with no available remedy. The acquired ordering has not established value over this simple control.

All 25 constructive repairs in the primary arm were verified under actual subsequent decisions, as were both incremental composition cases. These are history–position observations, not 27 unique wins. The primary arm with re-evaluation also completed all 25 within seven plies. There was no measured reliability advantage from commitment here.

## Why board 401 survives

The solver identifies column 5 as the sole winning student move. All six veto banks left the losing column 4 unchanged. Even exhaustively enumerating the supplied grammar refutes only column 7. After column 4 the opponent has no immediate win. Only column 6 creates a one-move threat, answered by another 6. The attacker then has no immediate win and no move creating another immediate threat. No additional forcing depth can fix this example. The verified teacher plays a quiet 5 instead. It must handle seven legal responses. A proof system that explicitly represents alternative reply classes is a better next experiment than lengthening a single forcing chain.

## PROOF-008 • whole games

Both seats on 320 fresh eight-stone starts partitioned into two disjoint panels. These continue previously exposed six-stone ancestors from the prior development partitions, excluding previous sampled parents and recorded opening states. No reserved group was used. Six histories share the same frozen competitive base and openings. Intervals use a t calculation across opening pairs after averaging histories.

| Against frozen Foundation 2 Direct | Score | Nominal 95% interval |
|---|---:|---:|
| Priority with commitment | 50.18% | 49.93–50.44% |
| Re-evaluate | 50.18% | 49.93–50.44% |
| Constructive only | 50.10% | 49.90–50.31% |
| Negative only | 50.08% | 49.92–50.23% |
| Frequency | 50.21% | 49.92–50.50% |
| Uniform random bank | 50.03% | 49.97–50.08% |
| Short ablation | 50.08% | 49.92–50.23% |
| Composition extension | 50.23% | 49.89–50.58% |

Primary scores were 50.36% and 50.00%. Neither cleared the registered gate. On panel two all paired primary averages equal 50%, so the zero-width empirical interval is uninformative about future openings. The six-fit interval of 50.06–50.31% conditions on these same openings. Commitment changed 22 complete trajectories relative to repeated judgement without changing any outcomes. No ARENA qualification or promotion.

The synthetic action panel used even training-side ancestors with exact boards and mirrors removed against the prior tactical panel, diagnostic turns and training inventory. Related trajectories can still share ancestry. The earlier 23 shared failures remained outside fitting. Solver grades were used only after choices froze. The procedure makes no inference about learned play against a general population of opponents.

## Costs and next experiment

The graph-backed scorers alone took 19–22 microseconds per input in this local process CPU microbenchmark. Running the additional combined bank of all control and treatment patterns took another 35–40 microseconds. These are medians of three passes per build on the same 8,192 boards. They exclude fallback IPC and final routing. Single-arm runtime and net savings over a full teacher are unestablished.

Next, test quiet intermediate actions. During training, require every possible reply to be covered by an explicit verified continuation. During play, permit only precompiled tests on the current board. Measure how many **avoidable** losses the richer language can prove before training another selector.
