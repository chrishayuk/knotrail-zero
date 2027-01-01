# Two local championship pilots

Both games use scores of 1, ½ and 0, legal start histories and paired colours. Each cell uses the same prefix of its game's independently sampled opening list. Arms are frozen across all ladders. Development and match evidence stay separate. No exact outcomes, third-party predictions or moves enter the learner. The experiments test a candidate generation. They make no changes to either released Connect Four generation.

## Othello I

The main factorial comparison uses one fixed representative (fit 0) of the previously successful VALUE local architecture. The earlier 70.63% was an average across fits. Fit 0 was not the best single fit by earlier score. We separately report fits 1 and 2 on UCT 100 and 300. This avoids choosing a winning seed on this panel.

|Entrant|Root|Leaf|Simulations|
|---|---|---|---:|
|Direct|Local judgement on the two highest proposals|None|0|
|Guided|55% prior mass assigned to Direct's action plus 45% uniform over legal actions|Rollout|100|
|Value|UCT|60% rollout plus 40% position estimate|100|
|Champion|Guided prior|Value blend|100|
|Consolidated|Mean of three one-hot Direct votes, ties favour lower index|None|0|

The stronger six-empty specialist is assessed separately. No full-game player calls it. Policy guidance uses prior-weighted selection at the root and conventional search below it. The value is a new 64-weight ridge regression (penalty 256) on signed occupancy from the side to move. The outcome comes from 1,142 distinct archived ADDRESS games for arm 0, sampled from ply 26 every five plies for 8,267 examples. We clip predictions to [−1,1]. This small fit introduces no new self-play. Value and Champion use exactly the same estimator. Uniform opposition uses the original UCT code with proof mode off. A separate regression compares choices with the original executable.

The 96 roots alternate between 16 uniform plies and six uniform plus 18 UCT 30 plies. Exclude older evaluation roots under rotations and reflections. Use eight paired seeds for the standard board. All ladder counts are in occupancy-independent opening pairs. Deep UCT comparisons taper to 24, 8 and 4 pairs. Alpha-beta searches three plies with disc differential at the cutoff. The learned players have no access to this heuristic. Edax uses one task, no book and levels 1 and 3. The independent neural comparator is the public AlphaZero General 8×8 checkpoint, in evaluation mode with canonically signed inputs and a masked policy argmax. No neural weights enter Zero. The checkpoint has no added tree search. There is no human calibration.

For the 5 ms CPU pilot, accrue 5,000 µs per non-pass decision by side and debit previous usage. Charge the mean CPU per unique input of the live Python policy batch, including completed subprocess CPU. Charge native search by process CPU with a two-simulation minimum. This is amortised accounting and may overshoot, especially near the end of a batch. It excludes match orchestration and IPC. Direct calls in this reference harness invoke subprocesses. These timings do not estimate an optimised single-request deployment.

For ratings fit a penalised Bradley–Terry model with draws as half points and fixed UCT 100 at zero. The Gaussian penalty has scale 400 Elo per other player. Use paired ladder games only, excluding clock, standard starts, endgame tests and supplemental replica games. The sparse comparison graph, unequal schedules and non-transitive matchups limit interpretation. Ratings describe this field only.

## Connect Four III

Arm 8 is Championship II, 6 is III and 7 is the atomic growth control. Arms 0–2 are the individual III fits. Original and old denote Championship I Direct and Guided respectively. The research layer transfers the same residual selection and conjunction/exclusion procedure used in the Othello consolidation experiment. It imports no Othello data. The earlier alignment and opportunity tests still define which moves may compete. On boards with at least two eligible actions, fit to centred log(1 + UCT 512 visits) on the first 96 games of each archived Connect Four stream. Choose the bonus for keeping the original leader on the next 32 games. Assess the last 64 games per stream separately for imitation. The archived development streams have been used in earlier work. Their last games serve as a secondary diagnostic.

Inputs include existing score heads, eligibility, their differences, top and runner-up indicators, span and the 480 candidate-centred activation flags. The shared inventor selects 24 terms per fit. The three score vectors are averaged before action selection. This experiment tests reuse of a prior computation as a Boolean operand and mixing of acquired signals. It does not train recursive navigation or a new search scheduler. The previous investigation policies are compared offline on the same archived games. The new search arm changes only the root scores in the Championship II Guided implementation. Championship references are read-only. The Rust scratch build is verified against Python on 4,138 decisions.

Use 256 fresh six-ply openings distinct up to reflection and board transposition, excluding the older opening panels, reserved prefixes and six-ply training states. Native ARENA is the primary opponent. Verify its legal direct argmax against the original Python implementation on all 6,705 positions. Include the Python tree on a smaller matched subset and compare standard search with the same budgets. Alpha-beta here is a four-ply terminal-only baseline with neutral cutoff and first-max tie resolution. The 25/100/1,000 ms pilots use 12/6/2 opening pairs per arm. Each side gets cumulative per-turn process CPU and pays for prior overshoot. The one-second test checks the harness. It cannot resolve small strength differences.

## Inference

Standings give percentages and contrasts give percentage points. Approximate 95% intervals use opening-pair means and their standard errors for at least 24 nonconstant pairs. Smaller or constant cells use conservative bounded Hoeffding limits. The endgame and history-specific replication deltas use paired normal intervals. Solver benchmark counts describe the fixed corpus. Games from the standard board test seed variability only. No multiple-comparison adjustment or evidence for population-wide superiority is claimed. Report all attempted entrants, including losses.
