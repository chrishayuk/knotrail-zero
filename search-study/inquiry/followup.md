# ADDRESS-014 · diagnostic follow-up

After seeing the late-game gap in 006–013 and the 1,024-board repeat, test whether
training on that distribution can transmit the search advantage. This is a new
study. Leave the original fits and competition closed.

Three independent sets of 3,840 six-empty boards sampled by random play,
one per game. Fit, calibrate and gate on successive 2,560, 640 and 640.
Compare the sign of the first UCT 512 preference, sign of four pooled
visit differences and unanimous strict preference with all disagreement
coded zero. Same boards and probes within fit. Compare local, global and
located readouts. Single uses one quarter of the available search evidence.
Primary exploratory contrast is agreement-trained located flip minus
single-trained located flip, paired optimal-move rate on 1,024 new boards
from seed 685700. Average three players before computing intervals. No
other selection. Frozen moves and random-game generalisation only.
