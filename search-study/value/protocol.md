# VALUE · protocol before qualification

The frozen proposal is the stateless CONTINUITY scorer with first-maximum
ties. No revision can change its weights. Use the three independent
histories and archives as in ADDRESS-014. Use only UCT preferences to
train, route, consolidate and revise. All exact answers are evaluation
only. No new tactical predicates, search or neural inference.

* Six-empty Othello. Use practice-0/1/2 from inquiry for training.
  Test on 2,048 new random games, one distinct board at six empties each,
  seed 686001. Pair board outcomes across arms and average the three fits
  within board. Primary comparison is learned choice of observation at
  one pack per decision against a local pack at the same read budget.
  Also compare top quarter of estimated value against uncertainty and
  random admission with exactly a quarter of the reads. Unrestricted
  deployment uses a fixed positive-value test and may keep the proposal.
* Whole games. Use the three earlier 192-game UCT self-play streams for
  separate mixed-phase training. Play UCT 100 from 80 uniform and 80
  mixed starts, swapping colours, seeds 686201/2. Same primary contrast,
  paired by opening. Also report an initial-board control with independent
  opponent streams separately. No test-time batch ranking in games.
* Each candidate investigation reads 24 paired predicates. All methods
  retain access to the same four packs. Compute time and storage are
  measured separately. Controls use a fixed local pack, random pack,
  and an uncertainty gate using the proposal margin. Report natural skips
  and action changes separately. Compare the routing decision with a
  post-hoc oracle and the acquisition of one consolidated pack.
* Test whether rejudging the mixed-phase readouts with new six-empty
  practice visits detects deterioration after the shift. Compare on the
  untouched random games. No six-empty labels from the assessment enter
  calibration. Separately refit the same procedure on archived Connect
  Four self-play and test held-out search agreement as a proxy.
* Report paired 95% normal intervals conditional on three histories.
  Exploratory secondary results are unadjusted. Ties count as correct
  when optimal. Risk is a missed maximum, distinct from the runner-up
  being strictly better. Keep all results local.
