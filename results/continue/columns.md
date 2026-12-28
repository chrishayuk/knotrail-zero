# CONTINUE result files

The [two-population ledger](sealed.txt) has no individual evaluation boards. Each method row begins with the population, history and method. The numeric columns in order give

1. Available wins with perfect switching.
2. Available wins with perfect choice of a single specialist for the entire game.
3. Verified wins.
4. Original SPECIALISE-100 wins retained.
5. GENERALISE-1000 wins retained.
6. Wins outside the union of all five specialists' guarantees.
7. Openings still winnable with perfect subsequent switching.
8. Wins also held by the final intermediate arm.
9. Wins also held by the entering player and every sampled intermediate checkpoint.

Method order for the board histogram is original, start, 250, 500, 750, middle, random, reverse, flat, clear, value. Original is the two-specialist selector. Start is the GENERALISE-1000 entry selector. Dates and middle follow the intermediate schedule, with middle denoting its endpoint. Random and reverse are the two other schedules' endpoints. Flat removes owner and intention, clear removes intention only, and value replaces the average correction with the realised outcome correction alone.

Each cluster row counts wins across all six histories for a single board, in method order, followed by switching potential, overlap of middle with original, overlap of middle with start, and frequency of this tuple. The bootstrap resamples these 600 board clusters with replacement 4,000 times per panel, preserving the paired policy results on each board. Intervals condition on the histories. The arms share data sources and the exploratory comparisons have no multiplicity adjustment.

The 18 training ledgers record every generation. Distance sums the number of decisions from a restart through the original winner's last move. Examples counts disputed states from finished episodes eligible for learning. Probe plies are charged through the last partial simulation. Completions and fixed count completed probes with selector or fixed-expert continuation respectively. The two error columns sum squared prediction errors before each online update. Protected, kept and total are complete training-panel counts, with the accepted revision and correction scale at the end of the row. A zero revision denotes an unchanged incumbent.

In [curve.txt](curve.txt), calls counts own decisions and searched counts disagreements actually simulated. CPU time is the mean per own decision in microseconds. In [failures.txt](failures.txt), the first failing turn counts the player's own decisions, beginning at one, and changed owner refers to the previous own turn on a shortest witness.
