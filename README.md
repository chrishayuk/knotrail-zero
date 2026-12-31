> **Foundation development branch** · [Learn migration, player fixtures and notebooks](foundation/README.md) · [Studies, reproducibility and publication notes](RESEARCH.md) · [Stable release](https://github.com/chrishayuk/knotrail-zero/tree/main)

# Knotrail Zero

Can the learning loop of AlphaGo Zero be built without a neural network?

It has two aims:

- **Make strong players that learn as AlphaZero does, without a neural network.** Self-play, search and learned judgement, with everything that was learned open to inspection.
- **Prove the Knotrail engine.** Zero is a consumer of [Knotrail](https://github.com/chrishayuk/knotrail) with a workload unlike any other: it uses only the public interface, checks every result bit for bit, and measures where the engine should improve.

A research project begun on 27 December 2026. It plays games against itself, searches with Monte Carlo tree search, and learns an evaluation that is a small graph of generic operations. No neural network, no human games, and no tactic written by hand. The learning loop keeps its state in Knotrail Core 0.10.2. This branch uses Knotrail Learn 0.1.0 for paired qualification, controlled discovery comparisons and historical reopening. See the [migration guide](foundation/README.md) before opening legacy repositories.

**This is an experiment, not a library.** Results, failures and limits are in [REPORT.md](REPORT.md). In short: on tic-tac-toe and Connect Four the loop works, and on Connect Four the learned player is slightly ahead of conventional search at equal processor time (0.53 to 0.59 of the points, by training run). Training three times as long lost that lead. In a [shorter trial with varied starting positions](REPORT.md#starting-some-games-from-a-position-already-in-play), the learned player averaged 49.75% of the points against conventional search with ten times the simulations. Only one of three seeds reached 50%.

**What did Zero learn to do without search?** Across every four-move opening played in both colours, the three mixed-start policies averaged 64.60% against 30 simulations per move and 40.46% against 100. One earlier checkpoint scored 52.14% against 100 across five fresh match seeds. The [search-free study](results/composition/README.md) also tests recursive composition, tactical retention and what happens when the teacher gets more search.

[Completed research and storage inventory](results/maintenance/README.md) lists the studies retired from routine runs, the evidence retained and the recovery paths.

**[Zero Arena tournament](results/tournament/README.md)** tested 66 frozen players. Across all four-move sequences in both colours on three streams, the reflected replay repair scored 61.65% against MCTS 100 without search. Pairing it with a reflected consolidated value function gave 86.80% with 100 simulations. Reflected consolidation won the head-to-head league. The best score with 1 ms of processor time per side per move was 60.81%. Open **Tournament** in [Zero Arena](arena/README.md) to compare the players.

**[Championship qualification](results/championship/README.md)** repeats the 10× comparison over 14,406 games, tests Guided up to 10,000 simulations and examines all five consequential endgame errors. Zero Direct, Guided and Champion are playable in Arena.

**[Neural challenge](results/challenge/README.md)** trains Knotrail Zero and three independent AlphaZero-style opponents from scratch. Compare their [interactive learning curves](results/challenge/curves.html) offline or play the [neural opponents](neural/README.md) in Arena.

**[Zero III · Which learned relationships transfer?](results/represent/README.md)** compares conditional tables, recursive reuse and three neural controls on the same perfect evidence. In 12,288 games, the recursive player scored 11.13% against ARENA Direct and the whole-board control scored 18.60%. [Explore each learned connection](results/represent/inspect.html).

**[Zero III · The privileged teacher diagnostic](results/privileged/README.md)** isolates perfect instruction from competitive training. On 1,024 fresh openings the primary solver-trained diagnostic scored 23.61% against ARENA Direct. Visit imitation scored 25.27%. [See how training and transfer change with more examples](results/privileged/transfer.svg).

**[Zero III · Investigating partial preferences](results/investigate/README.md)** tests whether Zero can learn that one move beats another while leaving a third unresolved. The partial rule produced more correct comparisons and fewer reversals. Across 56,320 search-free games the study found no clear playing advantage. The partial learner lost more guaranteed strategies in all three 576-term histories. [See the three moves](results/investigate/partial.svg).

**[Zero III · Evidence, objectives and optimisation](results/objectives/README.md)** holds both vocabularies fixed. On 274 consequential cases, ranking actions reached 257 correct with exact evidence and 149 with Zero's own 64-simulation estimates. The independent search-free championship covers 44,032 games. [Compare the objectives](results/objectives/evidence.svg).

**[Zero III · Structural learning](results/structure/README.md)** tests whether conflicting teacher decisions can guide the discovery of new terms. Two vocabularies could express optimal decisions on all 618 sampled positions under a single set of weights. The fitted players remained far below that ceiling. [See the two boards that require opposite rankings](results/structure/witness.svg).

**[Zero III · Acquired Intelligence](results/zero-iii/README.md)** asks how much search a direct policy can internalise. [Two recorded boards](results/zero-iii/conflict.svg) show why a single reweighting cannot reproduce some decisions together. The first students gained strategies and lost others. ARENA Direct still won the independent matches.

**[Championship II · review](results/championship2/README.md)** brings the autonomous DISCOVER player into Zero Arena. Zero III Guided scored 58.45% against ARENA at one process CPU second per move on 512 fresh openings in both colours. Without search, Zero III Direct scored 35.55% against ARENA Direct. The [integration guide](championship2/README.md) covers the frozen players, paired controls and WebAssembly handoff.

**[Clock championship](results/clock-cup/README.md)** covers 5,632 games against the frozen ARENA Education checkpoint. Zero Guided scored 57.91% at one CPU second per move. Zero Direct scored 23.83% with both players search-free. [Terminal replays](results/clock-cup/replay/README.md) explain the simulation counts.

**[Independent ARENA comparison](results/crossover/README.md)** measures the frozen players on 6,705 solver positions, matches them against ARENA Education’s published neural checkpoint and records actual search throughput on six CPU clocks. [Review a game](results/crossover/review.html) to see exactly which moves surrender a win.

## Current research question

**Can Zero keep earlier abilities as it learns new ones?** Cumulative learning is the priority. One search-free Connect Four policy cleared all three original retention targets and scored 54.79% against 100 simulations per move on fresh four-move match streams. On unseen positions it lost nine solved answers relative to the later player. The [retention study](results/retention/README.md) traces 202 lost answers, tests five interventions and follows six training runs for 100 generations each. The [offline explorer](results/retention/explorer.html) shows how individual weight changes affected play.

The [30-generation comparison](results/context/README.md) separates weight drift from the effect of added patterns. Averaging the policy and evaluation beat both endpoints in follow-up matches with search, while losing 88 of 207 newly correct answers. The first learned context conditions offered no clear advantage over ordinary growth.

In a separate [bounded replay study](results/rehearsal/README.md), Zero tested private revisions for 120 steps per method and training seed. Looking up affected terms found 31.86% of historical examples harmed by a proposal, versus 13.00% for uniform sampling. The system could repair agreement with earlier search while still losing forced wins.

The [future value study](results/future/README.md) tested 576 pairs of memory choices in 2,304 private branches. Their effect on subsequent games was hard to predict. In 112 of 152 forced wins lost by uniform replay, Zero chose a winning first move and failed later. Averaging the starting and final policies scored 44.50% against MCTS 100 on three fresh opponent streams, up from 40.47% at the start. Forced wins still declined.

The [conditional strategy study](results/strategy/README.md) checks every legal defence against frozen direct policies. Sixteen of 27 lost guarantees still passed the original sampled-line test. Restoring the historical continuation recovered 20 of the 25 losses where the opening move remained winning. The [offline case explorer](results/strategy/case.html) shows how two learned computations changed a move and why the resulting policy could still lose. A separate 1% moving average scored 45.29% against MCTS 100 on fresh streams.

In the [wake and sleep study](results/consolidate/README.md), five-generation sleep sometimes improved the direct player during a session. Every schedule extended to 500 steps still lost earlier guarantees. A private repair that searched the first differing decision on defensive counterexamples improved fresh guarantees from 25 to 41 across three seeds. [Try a defence against the before, after and repaired players](results/consolidate/case.html).

The [counterexample repair study](results/repair/README.md) found that the first divergence still preserved a forced win in 85 of 172 failures. Repeated repair held more guarantees after 500 steps but weakened ordinary play. [Try two interventions separately and together](results/repair/case.html) on the same board.

In the [complete strategy study](results/capability/README.md), a learned handoff between two direct policies retained 71/71 original guarantees and won three positions that defeated both policies separately. The second cohort retained 68/80. [Play the three positions and remove a shared computation](results/capability/case.html).

The [routing study](results/route/README.md) recovered all 21 training strategies affected by term 176 using five learned tests. On the sealed population it lost four earlier wins and gained none. [Try the contextual switch and compare handoff times](results/route/case.html). A shared template dictionary preserved the full handoff with 46.6% less compiled storage.

The [specialist study](results/specialise/README.md) measured how much the historical players could achieve with perfect selection. On fresh positions the available ceiling grew from 221 to 362 guarantees while the learned selector went from 146 to 117. [Explore all 600 historical policies and six prospective histories](results/specialise/explorer.html).

The [frozen specialist study](results/select/README.md) trained only the selector for 500 steps. On a fresh panel it raised guaranteed wins from 182 to 214 across six histories, reaching 54.6% of the switching ceiling. [Try four positions](results/select/case.html) where every specialist can be beaten separately.

The [1,000-step selector study](results/generalise/README.md) found improvements over step 500 on four new tactical samples. On the final holdout the selector won 185 of 395 available strategies and retained 151 of 177 original wins. Three quarters of missed opportunities across the new samples still had a winning continuation after the first decision.

The [continuation study](results/continue/README.md) compared three training schedules with five frozen specialists. Intermediate and random starts tied at 328 complete strategies on two fresh populations. In a separate [guided pilot](results/continue/curve.txt), one simulated continuation at disagreements raised match points from 42.58% to 46.41%.

The [adversarial study](results/adversary/README.md) found 144 cases where the selector left the five specialists’ winning region before losing the theoretical win. Only 89 of 257 local corrections restored the complete strategy from the original position. Adversarial replay scored 349 guarantees against 354 for uniform sampling on two new panels.

The [capability study](results/achievable/README.md) asks which theoretical wins Zero can actually finish. The execution forecast ordered 54.84% of same-board comparisons correctly. Using it to [allocate a fixed number of rollouts](results/rollout-budget/README.md) helped more than using it to change moves directly. [Explore the counts by panel and training history](results/achievable/explorer.html), including the effect of fixing one failed decision.

In a [separate test of a sixth specialist](results/handoff-replica/README.md), two new fits kept all 1,473 guarantees of the entering player and gained 15 and 10. Both retained about 84% of the much earlier generation-100 wins. The one-pass selector remains the default.

One [combined player](results/accumulate/README.md) kept the 1,473 entry wins and added all 23 distinct refit gains. On four new panels it kept 728 and added 13. The learned alternative preserved every protected training win over 500 proposals but lost five entry guarantees on the new panels. Repeated lossless acquisition remains open.

The [immutable behaviour study](results/behaviour/README.md) repeated the A+B comparison on four more fresh panels. A+B kept all 737 entry wins and added six. Compiling demonstrations from 896 earlier configurations per history added another four and lost one. Every gain was a recovery. The direct player uses [up to five changes to A+B](results/behaviour/deltas.txt) per history.

Future acquisition studies should compare against A+B and report retention, historical recovery, discovery relative to a named inventory, and composition beyond individual components. Composition can overlap with either recovery or discovery. Track these by strategy identity and include inference cost.

The [interference study](results/interfere/README.md) found that 1,526 of 1,529 damaging revisions applied the same cell to conflicting decisions. [Inspect the paired training boards](results/interfere/explorer.html). Adding learned context restored 730 of 731 repairable failures and preserved all training wins for ten revisions in every history. On fresh boards the protected player gained 39 guarantees and lost 76 against A+B.

The [generalisation study](results/trust/README.md) found that 11 learned exceptions had support from ten positions, but none had support from ten separate games. Only one of six drafts passed both qualification waves. Across four sealed panels the resulting player preserved all 769 A+B guarantees and gained none. [Explore the thresholds and individual histories](results/trust/explorer.html).

The [symmetry study](results/symmetry/README.md) found that combining each frozen specialist’s scores across reflected boards increased search-free score against MCTS-100 from 40.34% to 47.11%. It gained 568 complete wins on fresh positions and lost 179 relative to A+B. [Inspect the proposals on 233 reflected failures](results/symmetry/explorer.html). The shared scorer remains experimental.

The [symmetry follow-up](results/equivalence/README.md) reproduced the advantage of shared scores across five opponent budgets. Fixing the orientation for a strategy transferred all 1,022 fresh guarantees to reflected boards but lost 176 A+B guarantees. One regression test shows how returning the same move with a different controller changes a complete strategy.

The [historical access and controller study](results/context-access/README.md) tested nine memory conditions. With independent self-play, summaries using 9.04% of the old lesson payload retained 114 of 183 original guarantees, against 83 for full replay. They acquired 19 fewer guarantees. The learned controller did not beat the simpler controls.

## What is in it

| File | What it does | Knows a game? |
|---|---|---|
| `src/game.rs` | Rules of "k in a row": tic-tac-toe and Connect Four | Yes, this is all of it |
| `src/mcts.rs` | Monte Carlo tree search, positions shared or not, stop and resume | No |
| `src/model.rs` | The learned evaluation: weighted counts of small cell templates | No |
| `src/learn.rs` | Fits weights, grows templates by beam search, keeps what held-out games confirm | No |
| `src/policy.rs` | The learned move policy: which moves deserve a look | No |
| `src/teach.rs` | Teaches the policy from the searches of self-play | No |
| `src/teach/compose.rs` | Learns how a pattern at one legal move changes the score of another | No |
| `src/cycle.rs` | The learning loop, step by step. Its state is a Knotrail repository, and a stopped loop goes on | No |
| `src/setup.rs` | Everything that decides how a loop goes, the version of its rules, and how both are stored | No |
| `src/gate.rs` | Whether a candidate replaces the holder: a fixed match, or games until the answer is clear | No |
| `src/mind.rs` | What a player has learned, evaluation and policy together | No |
| `src/selfplay.rs` | Self-play, the only source of experience | No |
| `src/starts.rs` | Starting positions drawn from random play, earlier players and their disagreements | No |
| `src/arena.rs` | Matches with processor time per move | No |
| `src/solve.rs` | Ground truth: full solution of tic-tac-toe, late Connect Four positions | A measuring instrument, never shown to the learner |
| `src/exam.rs` | Solved late positions as a test without an opponent | A measuring instrument, never shown to the learner |
| `src/tactics.rs` | A ladder of tactics, from the win at once to the win forced to the end | A measuring instrument, never shown to the learner |
| `src/plan.rs` | A prepared plan: the Knotrail graph read once, then run fast | No |
| `src/knot/` | The evaluation and a search as Knotrail graphs. `names.rs` holds every label and number of the format | No |
| `src/bin/zero/` | The experiments, one file each | |
| `src/bin/perf/` | ZERO-PERF, the benchmarks of the engine | |
| `arena/` | [Zero Arena](arena/README.md), a macOS app to watch, play and look inside | |

## Run it

```sh
scripts/check.sh                                  # build, all tests, file sizes; --arena adds the app
cargo run --release --bin zero -- truth           # ZERO-001, tic-tac-toe against its solution
cargo run --release --bin zero -- learn --game tic-tac-toe --seed 1
cargo run --release --bin zero -- learn --game connect-four --seed 1 --generations 10 --games 2000 --sims 300 --out work/c4-1
cargo run --release --bin zero -- learn --policy --game connect-four --seed 1 --generations 10 --games 2000 --sims 300 --out work/closed-1  # ZERO-014
cargo run --release --bin zero -- learn --policy --adaptive --game connect-four --seed 1 --out work/adaptive-1  # the adaptive gate; also --window and --past
cargo run --release --bin zero -- rejudge --file work/closed-1/learning.knotrail --pairs 2000  # ZERO-014, every candidate again; also exam, against-fixed, round-robin, experience
scripts/diagnose.sh 1 work/c4-stored-1/learning.knotrail  # ZERO-014, everything about where a loop stopped getting better
scripts/experiment.sh --train-only baseline 1 15 600
scripts/experiment.sh --train-only starts 1 15 600
target/release/zero compare --files work/experiments/baseline-1-15-600/learning.knotrail,work/experiments/starts-1-15-600/learning.knotrail --reference 10 --generation 15
target/release/zero direct --files work/experiments/starts-1-15-600/learning.knotrail  # every generation without search
target/release/zero direct --files results/depth/seed-1-gen-15.composition  # saved policy with and without its links
scripts/depth.sh  # after training both pilots for seeds 1, 2 and 3
scripts/composition.sh all 8  # after the three mixed-start pilots
scripts/composition.sh withdraw 8  # just the saved students, 100 down to zero simulations
target/release/zero direct-ladder --files results/retention/models/3-confirmed.policy --budgets 100 --match-pairs 2401 --match-seed 82001
python3 scripts/retention-audit.py  # cross-check the saved evidence
scripts/retention.sh all 8  # regenerate after the three mixed-start pilots
scripts/counterfactual.sh 1 COPY_OF_A_REPOSITORY 2 1  # ZERO-014, the loop goes on as if one verdict had been the other
scripts/full-loop.sh work/full-loop                   # the loop at full size against bench/full-loop, half an hour
scripts/baseline.sh > results/perf-baseline.txt      # ZERO-PERF-006, our evaluator on recorded positions
scripts/evaluate.sh work/c4-1 c4-seed-1 6 --seed 1 --games 2000 --sims 300  # arena, solved positions, ladder, ablation, Knotrail
cargo run --release --bin zero -- learn-policy --game connect-four --model bench/c4-seed-1.model --games 4000 --out work/policy.txt
cargo run --release --bin zero -- every-exploration --game connect-four --model bench/c4-seed-1.model --policy bench/c4-seed-1.policy  # equal processor time
scripts/perf.sh NAME [KNOTRAIL_CHECKOUT]          # ZERO-PERF, benchmarks of the engine
```

Every run is deterministic for a seed, whatever the number of threads. Processor times are not.

`zero compare` reads completed Connect Four generations. It tests the players on the same solved positions and open tactics, then repeats those tests with the learned policy switched off. The match scores use the full player against conventional search with ten times the simulations. Omit `--train-only` from `scripts/experiment.sh` for the full tactics and learning curves of a single run.

## Reading a template

A template is a few cells with the contents each accepts. It is tried at every place on the board, and the evaluation counts where it fits. In the pictures, rows are separated by `/`, top row first:

| Letter | Accepts | Letter | Accepts |
|---|---|---|---|
| `m` | mine (the player to move) | `M` | mine or empty |
| `t` | theirs | `T` | theirs or empty |
| `e` | empty | `s` | mine or theirs |
| `#` | off the board | `f` | mine, theirs or off the board |

Any other character is a hex digit for another set: 1 empty, 2 mine, 4 theirs, 8 off the board, added up. So `a` is mine or off the board.
