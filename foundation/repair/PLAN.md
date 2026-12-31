# Foundation 2 · Learning to repair

Freeze before generating new assessment boards. Preserve night exports, all
championships, website and the independent clocks. No solver or proof as a
training target. Never tune against these assessments.

* Trace the 57 Connect Four histories with Pons from the empty board to ply
  36. Record first and final surrender of a forced win for the eventual
  mover, later opportunities and whether the actual move was the incumbent's.
  These are generated paths, not games played by A. Board 36 in Othello o0
  is an immutable regression, excluded along with earlier panels.
* Six paired Othello histories. On the same 1,024+512 historical observations
  compare frozen strict imitation with ties-neutral imitation. New comparisons
  require at least 16 changed informative observations in discovery and 8 in
  private qualification. Add strict labels with identical minima as control.
* Use separate legal late Othello populations including agreement to learn
  policy choice. Each history gets 512 discovery and 256 private rows,
  six, four or two empties in 2:1:1 proportions. Six paired full-policy
  continuations, two fixed and four random opponents. No weights from test.
  Predict an A non-win, relative sampled success (ties neutral), a candidate
  repair (B wins all six and A does not, reverse for harm, rest neutral)
  and evidence for release (A beats B, all other observations negative).
  Ten private steps per fit. Export and re-open each graph before assessment.
* Primary contrast uses the identical all-root relative selector with root
  commitment versus repeated evaluation at every own decision. Compare
  fixed two-own-turn commitment and releasing B on learned counterevidence.
  Search-free arms only use the two frozen actions and acquired thresholds.
  Include both fixed policies and the supplied witness gate. Measure predicted
  failure versus fixable failure and actual B repairs. Diagnose earliest
  consequential divergence on B-only wins, enumerating legal replies.
* Two fresh disjoint sets of 512 six-empty boards, sampled after sealing.
  Verify every strategy against every reply up to first refutation. Compare
  per-board averages across six fits with paired approximate 95% intervals
  and show per-history variation. Require positive lower bound for commitment
  over re-evaluation and A on both panels, zero original losses for strict
  preservation. No competitive promotion based on endgames. All conclusions
  limited to this experiment. Follow-ups are exploratory.

## Separate Foundation 2 Guided feasibility trial

Fresh random legal Othello starts (8 or 16 moves), two panels of 64
colour pairs. Against Foundation 1 Guided at 2 ms single-thread CPU
per non-pass decision with per-side time credit. Use its existing fit 0
prior until eight empties. From there try the supplied paired witness
investigation of A and B. Keep A unless a sampled A non-win is paired
with a B win. Charge all probing CPU. Compare committing the chosen
prior for the rest of the game vs re-evaluating that prior each turn.
Both retain Guided MCTS with remaining CPU. Separately test literal
commitment to the chosen Direct policy without further search, disclosing
unused budget. Verify baseline fixed-simulation parity and terminal games.
Report paired-opening uncertainty, actual CPU and probe counts. A pilot,
not a promotion or a guarantee of preserving the Guided player's wins.

Early fitting check, before assessment. Strict release produced no
proposals on the first three training histories. Retain that arm and
add an exploratory reverse relative selector on the same rows, treating
equal scores as neutral when deciding whether to release B. Do not
substitute it for the primary contrast. Temporary release is one-way
at a later actual decision. Forced passes are not decisions. A two-turn
hold renews after every two non-pass own moves.

Guided control before clock access. Foundation 1 Guided uses fit 0 (B)
as the root prior, whereas A is the Direct incumbent. Include a fourth
arm that simply changes the prior to A in the final eight empties.
This isolates the added value of probing. Randomise arm order by opening.
Time engine decisions with the Foundation CPU clock. Use the same random
streams across arms, alternate seats, no endgame solver, no opening book.

Exploratory complete-game check after endgame diagnosis, before Direct
games. Reuse the Guided opening list for paired, search-free matches
against A. Apply the all-phase neutral imitation programme on every
disagreement. For late programmes use A until six empties, then evaluate
commit, renew, two-turn, both release policies and the repair selector
as in the proof experiment. All histories, both colours. Different move
budgets and opponents preclude comparing raw Direct and Guided scores.

## Exploratory after the primary results

Test the supplied witness rule at each decision. Compare initial
commitment against resetting to A or keeping the current policy as the
default until a legal non-win for it and a paired win for the other
policy occur. Use the same six completed paired lines at any reached
node, including same-action decisions. Preserve the original root tapes.
Proof labels only check the completed policies. Log every node on the
checked trees, distinguish victories unavailable to either policy and
count what was lost from the initial commitment. A static commitment
costs fewer probes. No new fit or competitive claim. The panels have
already been examined, so new empirical gains need independent testing.

Holdout for the witness comparison after panels 0 and 1. No policy
changes. Draw one additional excluded-by-symmetry panel of 512 six-empty
roots (seed 9664019, root probe seed 9664020). Require all hold wins
preserved, at least one additional guarantee outside both fixed policies,
and report both directions of disagreement with reset. No inference
about relative competitive strength. Reuse the identical witness code.
