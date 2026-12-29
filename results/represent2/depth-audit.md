# REPRESENT-024 · How early can a mistake be disproved?

The complete ledger of the six-ply primary match shows 79.5 of 85 net points conceded at plies 12–25. Investigate which mistakes admit a short counterexample. This is a post-match diagnostic with all participants frozen. Never play a move with this procedure.

On every actual turn of both players, bound each action's achievable return using legal continuations up to 1–10 plies. A terminal gives its actual score. A frontier at the depth limit is entirely unresolved, from loss to win. Back up lower and upper limits separately. A move is **refuted** when its upper bound is strictly below the largest lower bound for a legal alternative. Such a move cannot be optimal. Also report the weaker, practically useful signal of a loss already proved when some alternative has not yet been proved losing. A missing refutation does not make an action safe.

Check every bound against the independent post-match labels, and all shorter horizons against longer ones. Tabulate the fraction of concessions exposed at each horizon and separate differences in the two players' costs. Preserve the precise distinction between detecting an error and recovering game points. There is no further player selection on this evidence.
