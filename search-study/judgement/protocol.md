# JUDGEMENT • Othello, local exploratory protocol

Freeze the CONTINUITY board player as the score offset in each history.
Expose the identical dictionary of 254 current nonzero contribution flags
from three frozen USE scorers in shuffled order. Keep previously learned
weights, masks and persistence unchanged. The learner sees flags, coarse
occupancy, score leaders and rollout visits. No solver information, witness
positions or privileged term ids enter fitting.

Train each history on a new 192 games of UCT 512 self-play (679101–3).
Every arm shares the full moment screen. Keep 96 candidates per family
and fit 24 distinct rules by damped gradient updates on visit cross entropy.
Every readout uses two term lookups, a context lookup and a coefficient.

* Additive uses one firing and two unit factors.
* Interactive uses two distinct firings.
* Conditional gates a pair by occupancy or leading status.
* Arbitration uses a pair to adjust competing leaders. Its signed factor
  is the difference of two top-action indicators among three USE policies,
  the original base and the frozen CONTINUITY board readout.

Freeze before generating openings. Primary comparison is arbitration minus
additive against UCT 100. Use 192 uniform 16-placement openings and 192
openings with six uniform placements followed by 18 UCT 30 placements.
Use both seats, shared opponent randomness, three histories and equal
weight per opening. Pair differences by opening across seats and histories,
report approximate 95% intervals conditional on these fits. Other comparisons,
individual families and exact endgame and witness diagnostics are exploratory.
No winner selection or retraining. Inspect the requested pair only after fitting.
A successful reproduction requires independent selection of the joint condition
and evidence it helps elsewhere. Correcting one position alone is insufficient.
