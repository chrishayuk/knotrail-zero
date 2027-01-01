# Connect Four Direct · Can Zero win without search?

**Keep the video ending and all six Foundation 1 references unchanged.** The new Direct player beat the incumbent in held-out games and closed part of its deficit against native ARENA Direct. It missed the external gate. Both independent confirmation panels remain undrawn. No promotion.

[Challenge two strategies](TwoPaths.html) · [Executable notebook](Direct.ipynb) · [Reconstruct the evidence](RUN.md) · [Registration](PLAN.md) · [Results](results/summary.json)

## The frozen comparison

Each row uses both seats on 256 fresh six-placement openings. A draw counts as half. Columns 2 and 3 use the same openings within each row. The two rows have distinct openings.

| Opponent | Foundation 1 Direct | Foundation 2 mean [95%] | Predesignated build 0 [95%] |
|---|---:|---:|---:|
| Foundation 1 Direct | 50.00% | 59.55 [57.05, 62.06] | 58.98 [55.54, 62.43] |
| Native ARENA Direct | 37.99% | 45.31 [42.41, 48.21] | 46.97 [43.23, 50.72] |

The paired improvement against ARENA was **7.32 percentage points [3.83, 10.82]**. Build 0 won 229, drew 23 and lost 260. It won 96 games the reference failed to win and relinquished 39 reference wins. Individual scores were 46.97, 46.68, 45.12, 44.34, 44.73 and 44.04%. Historical percentages from other starts are unsuitable for this contrast.

Intervals use two-sided t limits across opening pairs with histories averaged first. Across the six fit means on the same starts the corresponding intervals were 58.29–60.81 against F1 and 44.02–46.60 against ARENA. Each estimate captures one source of variation. Shared selection, overlapping possible training states and a single opponent limit inference. The first fit was used in development and predesignated. The remaining five use separate random seeds. No fit earned a second native panel.

## What the player does

Each student learned 220 additive decision trees of depth at most six. Tree traversal tests attributes. It never expands the game tree. The [deployed binary](play.cpp) annotates the legal landings on the current board, filters immediate wins and dangers, scores allowed alternatives and gives priority to fixed double-threat patterns. When the best score and the incumbent's differ by at most 0.05 it defers to the [original autonomous Direct policy](../../championship2/README.md). The units are learned score units. No inference simulations, book lookup, opponent model or stored position answers. The challenger can evaluate several moves and call F1. Avoid saying it performs a single evaluation. Native ARENA uses the highest legal policy output of the [championship executable and weights](../native-clock/inputs.sha256) with zero search.

Humans supplied the game rules, action mask, spatial operators, 188 attributes, heuristic, depth and cost limits, learner, fixed guard, tie order and possible margins. The attributes include parity, support height, linked gaps in the 69 lines, contested columns and competing threats. The learner chose attribute thresholds, compositions and score adjustments. The common route was selected by development games against F1. There is no evidence of invention of an unsupplied operator.

The [training-only search](teach.cpp) used finite-depth heuristic negamax with a transposition cache, tactical checks and randomised play. Autonomous starts, skipped plies, at least two remaining alternatives, and some intentionally exploratory moves gave 16,384 scored roots per final seed. Terminal outcomes encountered in bounded training are ordinary game outcomes. No solver or ARENA output supplied supervision. [Fitting](train.cpp) subtracts board means from the residual targets to focus the rules on differences between moves. Search depth 10 includes the scored action. It is a heuristic horizon with static checks at the leaf.

Odd-hash six-ply groups including reflections are excluded from sampled teaching paths at six and beyond. Earlier short roots can still be used. Evaluation starts exclude Championship I, II, the native clock record, clock cup, RC2 private and examination starts, and the other panels here up to symmetry. This separates starting groups, without ruling out transpositions further down a game, internal search-node exposure or older ancestral overlap. These panels test play from six stones. They do not establish performance from the empty board.

## What helped in private play

The same 256 development pairs were reused. The following controls are exploratory. The first pilot had a mask defect affecting support offsets across a column sentinel. The [invalid traces](results/legacy/) are separate. Corrected results below use column masks and pass a grid and reflection test.

| Build 0 against F1 | Score |
|---|---:|
| 8-ply, 8,192 roots, 30 features | 49.22% |
| Same, 96 features | 55.37% |
| Same, 134 features | 56.25% |
| Same 134, absolute value | 51.76% |
| Same 134, depth-one learners | 45.02% |
| Same 134 at 2,048 roots | 51.76% |
| 8-ply, 24,576 roots, 188 features | 56.74% |
| 10-ply, 16,384 roots, 188 features | 60.35% |
| Same 10-ply, odds matching | 51.95% |
| Both training tapes combined | 53.81% |

The first six use 140 trees. The last four use 220. The deeper and shallower tapes differ in distribution, size and seed. Across all six ten-ply fits the unassisted model scored 57.76%. Adding the static guard gave 57.93%. Adding fallback at 0.05 gave 60.07%, versus 59.64% at 0.15. All choices preceded external assessment at 0aae00ad.

The [matched depth check](SCALE.md) replaced the ten-ply teacher with twelve on identical training boards after the external gate. There were 1,200 disjoint sets of preferred actions and 13,757 exact ties between the sets. On separate internal starts, performance against F1 went from 61.43 to 63.38%, a difference of +1.95 [−1.45, +5.36]. The deeper student scored 49.61 [46.70, 52.52] against its sibling. The added work failed both criteria for further scaling. One exploratory history only.

## Where the deficit remains

On the earlier [256 recorded games](results/past.json) the reference made 455 errors versus ARENA's 318 across 5,251 identical decision occurrences. Neither missed immediate wins. F1 missed no avoidable immediate blocks. On the new 512 build-0 games, all three players were queried at each of 10,883 decision occurrences. A mistake moves to a worse win, draw or loss class than the best legal move. These are correlated observations on different trajectories from the earlier analysis.

| Stones | Occurrences | F1 errors | Build 0 errors | ARENA errors |
|---|---:|---:|---:|---:|
| 6–7 | 980 | 127 | 121 | 118 |
| 8–13 | 2,476 | 348 | 315 | 283 |
| 14–19 | 2,257 | 254 | 195 | 159 |
| 20–25 | 2,015 | 138 | 94 | 94 |
| 26–41 | 3,155 | 73 | 31 | 37 |
| All | 10,883 | 940 | 756 | 691 |

[Stage audit](results/attribution.json) found zero cases where the legal mask excluded every optimal move. Before fallback, the scorer missed the best class 784 times. Its top two missed only 323 times. That leaves **461 misses with an optimal runner-up**, a hindsight opportunity. The static guard changed 65 choices and no outcome classes. Deferral repaired 132 and spoiled 104. Across the full comparison with F1, 350 mistakes were repaired and 166 introduced. Among 1,946 actually chosen winning moves, 265 occurred on trajectories that later failed to win. Multiple such moves can occur in the same game. This audit cannot assign the match gain to one feature or establish a counterfactual full-game score.

On the historical 6,705-position panel mean accuracy increased from 89.08% to **92.15%**, short of 95%. Mean gains and regressions were 334 and 128.5. Excluding 577 positions matching any depth-ten teaching root up to reflection gave 90.27% and 93.69% on 6,128 positions. This is a retrospective diagnostic with incomplete older ancestry.

On 96 historical all-reply tests F1 guaranteed 66 wins. Fits 0–5 guaranteed 69, 72, 69, 69, 70 and 70. Five fits preserved all 66. Fit 4 gained five and lost one. [Board 60](TwoPaths.html) has exactly one winning move, column 3. F1 chose column 7. All six found column 3 and converted it against all replies. Build 0 already ranked it first before the guard. Board 37 shows the cost of a later change with the same first action. Both are selected illustrations.

## Cost and architecture

Final teaching visited 2,206,880,410 nodes in 101.88 process seconds. Fitting used 565,320 action rows and 77.56 seconds across six fits. The depth-12 follow-up alone used 59.95 seconds of teaching and 9.92 of fitting. Separate cost files include the development fits. These omit evaluation, invalid pilots, orchestration and waiting. Text scorers add 179,770–188,735 bytes each plus the existing F1 dependency, executable and graph metadata. On a local sample of 3,072 reached positions, mean process time per challenger decision through Python and native code was 44.54 µs versus 17.06 for F1. This includes the challenger parsing board histories and the incumbent taking prebuilt states. Timing is indicative, unbalanced and machine dependent.

[Learn alpha](../alpha/README.md) records teaching groups, the tape hash, acquisition grants, score blocks, dependencies, scope and a shared choice. The rehearsal consumer authorises the assembled programme on cold reopen. A single definition hit the storage limit. Twelve ordered blocks per scorer and a digest check solved that locally. Withdrawing one required grant blocked execution in all six fits. Historical pins restored it. Training, fitting, selection and strategic verification remain Zero code. Recommended Learn work includes a checked multi-block executable manifest and explicit cross-history selection ancestry. Treat missing ancestry as unknown. Raw native code can bypass the consumer.

**Next test.** Focus on 8–19 stones. Train a paired advantage rule on the two highest autonomous alternatives using whole opening groups held out of the label producer. Compare with a frozen simple margin, identical-budget random changes and unchanged play. Track newly lost wins as well as repairs. Preserve the sealed panels until a new, predeclared nomination passes an independent screen.
