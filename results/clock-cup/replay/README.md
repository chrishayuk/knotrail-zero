# What a simulation counts

We replayed every decision in the [earlier 800 clock games](../../crossover/clocks.md) at its recorded simulation count, outside the championship clocks. All **19,670** selected moves matched. The replay kept the same weights and selection, expansion and backup rules. We counted the leaves after each search.

## Why the apparent advantage grew

A counted simulation can expand a new nonterminal node, discover a terminal node, or reach a terminal node that has already been visited. That third event backs up an exact game outcome but needs no model evaluation. Each row below divides the median for Zero Guided by the median for the ARENA wrapper. They measure different units of work.

| Pilot clock | Simulations | Nodes reached at least once | Nonterminal expansions | Expansions on identical opening boards |
|---|---:|---:|---:|---:|
| 1 ms | 98.00× | 75.00× | 71.00× | 58.50× |
| 5 ms | 113.70× | 73.40× | 70.20× | 65.60× |
| 10 ms | 116.04× | 67.83× | 70.50× | 61.18× |
| 25 ms | 170.00× | 76.31× | 72.62× | 65.14× |
| 100 ms | 337.99× | 70.23× | 67.08× | 81.80× |
| 1 second | 406.49× | 21.61× | 18.85× | 80.17× |

Across the pilot's one-second games, Zero made a median of 606,483 simulations per move, including a median of 13,570.5 nonterminal expansions. ARENA made 1,492 and 720 respectively. The 406× comparison greatly overstates the difference in new nodes evaluated. Removing terminal visits eliminates the rising trend across all moves.

On the first move alone the players faced exactly the same 16 boards at all six clocks. The ratio of median simulations on those boards went from 59.5× to 68.56×. Later turns include different boards and phases for each engine. Restricting to the same 16 opening pairs but retaining all later turns gives 101× and 406.49×. The same-board comparison is small and specific to early positions.

## Weighting matters

At one second, pooled repeat visits to terminal nodes accounted for 95.49% of Zero simulations and 98.71% of ARENA simulations. Pooling gives much more weight to turns with many cheap repeats. Averaging each turn's fraction equally gave 74.31% and 48.17% respectively. Neither percentage estimates time spent at terminal nodes. No CPU time was attributed to individual search operations.

The Zero search shares nodes reached through transpositions and may evaluate several children on one expansion. The ARENA wrapper expands a tree and makes one neural evaluation per nonterminal expansion. A node count is specific to the implementation. Neither ratio measures independent lines of reasoning, and terminal backups can affect the selected move.

## Reproduction

The [Rust replay](../../../examples/terminal_visits.rs) counts visits to leaf nodes with no edges. For this Guided configuration every nonterminal leaf expands on first visit, proof cutoffs are disabled, and the count of expanded nodes plus terminal hits must equal the number of simulations. The [neural replay](../../../neural/recount.py) uses the terminal flag and independently checks the same identity.

Each row records clock in ms, game index, turn after the six-ply start (zero based), terminal hits, distinct terminal nodes, and value evaluations. Index the corresponding original clock or extended file for total simulations, CPU and transcript. The [summary](visits.csv) includes all games, the 16 common opening pairs and the identical first decisions. The 1 ms row retains the original neural minimum-latency limitation.
