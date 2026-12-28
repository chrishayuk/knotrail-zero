# Reading the GENERALISE ledgers

In [panels.txt](panels.txt) and [sealed.txt](sealed.txt) each line begins with the population, history and row type. The numbers following the row type have the following meanings.

| Row type | Columns in order |
|---|---|
| old, now, 250, 500, 750, 1000, random, priority, skip, small | Original wins, whole-policy oracle, switching oracle, method wins, original wins kept, SELECT-500 wins kept, wins outside the union of specialists, opening choices matching step 1,000, openings preserving a switching win, wins common to old and all four dated checkpoints and this method |
| votes, features | Number of distinct observations at disputed, oracle-feasible roots, singleton observations, best possible number of viable openings under that representation |
| agreement, four_one, three, split | Oracle-feasible roots, original wins, step 500 wins, step 1,000 wins, viable step 1,000 openings, roots with multiple viable proposals |
| proof1, proof17, proof65, proof513 | Original wins, step 500 kept, step 1,000 kept. The suffix is the inclusive lower bound in decision calls of the original winning proof |
| cluster | Original wins, step 500 wins, step 1,000 wins, switching oracle, step 1,000 original identities kept, number of distinct roots with those six-history counts |

The original selector is the two-expert step-100 SPECIALISE player. The five-expert step-500 SPECIALISE selector is now. Numbered rows are SELECT updates on the same five frozen experts. Random means the unqualified set fit on uniform disagreements. Priority fits disagreements ordered by the size of their largest voting group, smallest first. Skip is the calibrated shortcut and small is the separate imitation policy.

The self population has 300 distinct roots per history and no shared clusters. Each other population has 600 common roots across histories. Proof calls count own turns in the unrolled tree, including revisited states. They measure the size of a successful strategy under one player, not optimal game length.

Per-history study, evidence and gates extend the [SELECT definitions](../select/README.md). Budget compares verifier work at each update. Fit records the disjoint sample counts within the compression stage and compiled payload bytes. Games reports per-method wins, draws, losses, calls, skipped votes and mean CPU microseconds per decision. Overlap counts canonical roots of previously exposed panels also present in the extended probe or compression data.
