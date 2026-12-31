# Foundation 2 • Retention championship screen

Freeze before play. Preserve all six references. No promotion on a screen.
Othello primary test is Retain against frozen Guided at 5 ms, with 2, 10
and 25 ms secondary. Use 64 new paired openings (8 or 16 plies), common
across clocks, colour reversal, paired opening intervals, no pooling as
independent samples. Require lower 95% bound above 50% to advance at 5 ms.
Investigate only with eight or fewer empties. Begin at Direct A, switch
only on a non-win paired with a win by the alternate on the same opponent
tape. Repeat from the retained policy on the next own decision. This governs
the prior alone. No Direct guarantee transfers to MCTS. Charge probes inside
the process CPU clock and reinvest remaining time into simulations. Compare
with resetting to A each decision on the same 64 pairs at 5 ms. Report lines,
time and simulations without assuming savings. For 32 shared paired openings
each compare both Retain and frozen Guided with matched 5 ms UCT, Edax level
1 and AlphaZero General Direct. External opponents have fixed settings and
are not time matched. Report the engine charges and external CPU separately.

Connect Four Direct. Freeze six independent Learn fits before solver access.
Propose unused legal actions using local observations and sampled outcome
differences vs A. No solver input. On two fresh panels of 512 roots each,
estimate WDL-optimal moves, gains and harms vs A and coverage when neither
source is optimal. Include a matched random unused-action control. Keep
c1-241 out of acquisition. No competitive promotion from an endgame panel.

Othello learned commitment. Use six histories, disjoint discovery and private
qualification. Compare a learned conditional release with unconditional
reconsideration and commitment on the same independent endgames, measuring
every-reply guarantees and switch counts. No assessment labels in learning.
These mechanism checks are exploratory. Log negative results.
