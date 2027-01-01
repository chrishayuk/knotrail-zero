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

### Implementation detail before diagnostic labels

Use 32-ply Connect Four positions from legal nonterminal random trajectories,
two panel seeds 936201 and 936202. Supply gravity and adjacency counts on
four axes, a left-to-right tournament between unused actions and a second
fit on disjoint evidence for permission. Score the uniform unused alternative
by its exact expectation conditional on the same board. Separately replay the
known prefix. Othello uses frozen Repair relative fits to start a commitment,
new release fits trained on later decisions with the current policy first,
age in own decisions, initial policy identity and local context. Compare
against the same start fit held, renewed, or conditionally replaced. Examine
two further panels of 512 six-empty positions, seeds 944122 and 944123.

### Exploratory transfer after the 32-ply ceiling

A was optimal on 1,021 of 1,024 roots. Without changing a fit or selecting
one history, add two fresh 512-root panels at 20 plies (seeds 936311/12).
Exclude either side having an immediate winning placement. Selection is
based only on the position, before source choices or solver queries.
Primary diagnostic is optimal coverage on roots missed by both sources,
against uniform unused actions. Break out roots with a forced win.

### Accounting control, diagnostic only

Use the first 32 paired 5 ms retain-vs-base openings. On the first
investigated decision of each game, replay all twelve lines and compare
with short circuit on the same state, random tapes and incoming commitment
at a fresh 5 ms allowance. Alternate timing order. Both must choose the
same prior. Compare probes and achieved simulation counts. Independently
replay every investigated decision on those games and verify the logged
prior, line count and final move with its recorded simulation count.

### Exploratory state interventions after Direct assessment

No accepted release predicate used duration. With the fits fixed, suppress
switches that leave the emitted action unchanged, or reconstruct current
policy from the initial selector on each later turn before applying the
same release fit. Reuse exactly the same assessment roots. Check for newly
lost and gained guarantees and report both directions. This is diagnostic.
