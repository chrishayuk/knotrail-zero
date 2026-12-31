# Foundation Championship 1 · Stage 1 registration

Freeze foundation/learn f49111bb and foundation/results/baseline.json SHA-256
ad309082daa2220a3ed2577083ebedcc19e72e13d88cfda8c3e2dcd082ea8045.
Championship II Direct, Guided and Champion enter Connect Four III unchanged.
Othello I uses the three Foundation incumbents (VALUE fit 1, Guided and
Champion fit 0). No tuning, learning, replacement, release or website changes.
This is a multi-event comparison. No aggregation across different opponents,
clocks or positions. No early stopping on results.

All counts below are **openings**. Swap colours on every start. Seed 4631001
for six random Connect Four columns excluding historical panels and reserved
starts, 4631002 for random legal Othello starts alternating eight and sixteen
placements. Deduplicate board symmetries. Use common prefixes across events.
A win scores one, a draw half. Report opening-pair means and nominal 95%
normal intervals from the sample SD of those means, paired differences for
shared openings. These describe variation over starts at fixed fits. No
multiple-testing or training-history inference. Clock games are measured
realizations, replay the actions rather than expecting identical timings.

* Primary Connect Four event is Guided against native ARENA at 25 ms of
  process CPU per turn on 128 pairs. Repeat for Champion and plain UCT.
  Each seat carries underspend and debt within its game. Include policy,
  tree setup and disposal, exclude loading and transport. Record actuals.
  Also play 128 pairs each Guided and Champion vs native at 100 simulations
  each and 512 Direct vs native Direct without search.
* Primary Othello event is Champion against UCT 100 with 100 simulations
  each on 512 pairs. Include Guided and search-free Direct. Also play
  Guided and Champion against UCT at 5 ms CPU each on 128 pairs each.
  Each entrant faces AlphaZero General direct (256 pairs), Edax levels 1
  and 3 (256 and 128 pairs). These are settings, no claim of equal time.
* Both games, each entrant vs UCT 30/100/300/1000/3000/10000 with
  128/512/256/128/64/32 pairs respectively. Direct never searches.
  Other entrants use 100 simulations outside clock events. Also 128 pairs
  per internal round robin edge and per historical match. Compare like
  roles against Championship I, and each Othello entrant against early
  learned and recursive persistence policies.
* Accuracy outside play. All 6,705 Pascal Pons cases, all optimal moves
  accepted. Othello 1,024 legal six-empty positions seed 4631003, at
  least two choices, optimal win/draw/loss from exhaustive continuation.
  Evaluate all incumbents on identical boards. No labels enter players.
* Stage 2 waits for shared acquisition. Require fresh hidden starts,
  independent fits, direct challenges against the frozen role, external
  strength, actual CPU and storage, separate capability gains and losses,
  restoration and browser parity before a promotion decision. Keep this
  panel for regression only. No automatic promotion on a stage 1 score.
