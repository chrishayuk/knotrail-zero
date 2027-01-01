# CONTINUITY

Freeze 755255f and hold game 6077 out of fitting. Use UCT 512 visits
only, 128 new games per history (677101–103), 96 fit / 32 validation.
Keep three frozen USE policies, with additional matched board-only,
historical and conditional corrections. Histories start empty. Never use
an oracle, tactical annotations or future moves as input to training.
Test saved models after selection by validation cross-entropy.

For diagnosis audit the frozen selected arm against UCT 30 from both
previous panels. Solve the last eight empty squares. Count a winning
move with another own decision two plies later as a chance to continue.
Count lost game value at the next decision, not a later game loss.
Also report per-game incidence, forced responses and historical access.
Assess actual complete conversion on a separate bounded sample.

Primary comparison is gated memory vs stronger board-only correction
on 128 fresh paired 16-placement starts vs UCT 30, same random streams
for all arms within each seat. Average across three fixed policies and
both colours per opening. Opponent takes no part in model selection.
Keep uncorrected, memory removal, and ungated controls. Independent
structural transfer to Connect Four is secondary. No production changes.

Freeze layout after validation, before fresh games. Board features include
three frozen scorers and their current contributions. Compare last turn,
0.7 decaying trace, learned gate and an intervention that discards the
trace upon rejection. The gate compares rolling vs board-only on games
80–95, after fitting weights on games 0–79. Hold 96–127 for validation.
No parameter is selected by match scores. All starts have empty history.
New openings 677301, opponent and tie streams 677403 and 677404.
For complete conversion compare the arms on the first 64 random legal
four-empty paths from 677501, averaging histories
by root, no context before the root. Test every legal opposing response.

After UCT 30, repeat parent, board and gated against UCT 100 on 96 new
paired starts (678301, seeds shifted by 10000 match ids). Additionally
test prospective forecasts, a secondary comparison. Predict the future
visit share of unplayed alternatives from current observations only.
Use games 0–79 to fit forecasts and 80–95 to fit their influence,
including signed interactions with current evidence. Predefine an
intervention that removes the forecast. No extra tactical inputs.
Evaluate fresh, compare with board-only and audit conversion separately.
