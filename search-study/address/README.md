# ADDRESS · Can a computation choose where another computation looks?

[Protocol](protocol.md) · [Reproduce](reproduce.md) · [Programs](results/instructions.csv) · [Previous JUDGEMENT study](../judgement/README.md)

**Yes, in a supplied spatial language.** A learned test selected different
destinations on different boards for the same candidate move. Changing
one destination could reverse a guaranteed outcome. We found no reliable
advantage over counting activations globally. Broad observation and
useful selection remain separate problems.

## A lookup that preserves a win

This legal position came from an independent random game. X is to move.
The same search-free player handles every subsequent X decision.

```text
  ABCDEFGH
1 .XOOOOOX
2 OOOOOOOO
3 OXOXOXO.
4 OXOOXOOO
5 OXOXOOO.
6 OXXXOOOX
7 OXOOOOO.
8 XXXXX...
```

History 1, slot 3 evaluates A1. Frozen base test 59 from history 0 opens
the gate. The instruction follows the southeast diagonal, looking for base
test 49 from history 0. Its first match is G7. Consumer 21 from history 1
fires there and adds 0.15487 to A1. B2 was the most common destination
of that slot for A1 during training. We also saw B2 on a different fresh
board. Forcing just this lookup back to B2 leaves the gate, every weight,
every other score contribution and the entire subsequent policy unchanged.

| Lookup | A1 score | H3 score | Choice | Perfect continuation | Worst margin with this player |
|---|---:|---:|---|---:|---:|
| Learned G7 | 0.29786 | 0.14485 | A1 | +18 | **+8** |
| Substitute B2 | 0.14299 | 0.14485 | H3 | −6 | **−8** |

The last column enumerates every legal defence, pass and tied player
choice to termination. The values are disc margins for X. The solver
was used only after the players were frozen.
[Exact path, scores and proofs](results/random-demonstration.json)

### The same rule can help and harm

Two positions from frozen-player matches used **the same** history 1
slot 4 for H8. It follows the decreasing row direction to the first
match of consumer 25 from history 2 and reads base test 48 from history 0.
Both lookups returned false. Substitution at H7 returned true in both.

| Row | Learned destination and choice | Worst margin | With H7 instead | Worst margin |
|---|---|---:|---|---:|
| 1724 | H1 → G8 | +4 | H8 | −6 |
| 2130 | H2 → G7 | −6 | H8 | +6 |

[Both boards and complete histories](results/league-demonstration.json).
These examples were chosen after diagnosis for clear intervention effects.
They show causal dependence on the address. They cannot establish how
often it helps. Each intervention replaces one read on one candidate once.

## Is navigation useful on average?

The six new readouts share 254 frozen tests, the CONTINUITY board-only
offset, training streams and a dense execution schedule. Each adds exactly
24 instructions and coefficients, 384 bytes in total. No player searches.
All tests below used the corrected freeze at 0343605.

| Readout | How it gets evidence | Score vs UCT 100 |
|---|---|---:|
| Frozen | Unchanged board player | 67.32% |
| Local | Two tests at the candidate | 67.27% |
| 001 | Pool all 254 global counts in 24 buckets | 66.62% |
| 002 | Select individual global counts | 66.88% |
| 003 | Learned relative offset | 65.10% |
| 004 | Read at the first matching location | **67.45%** |
| 005 | Repeat at later matches until success or exhaustion | 66.23% |
| Blind | Same 004 weights, always read the immediate neighbour | 66.41% |
| Once | Same 005 weights, stop after one match | 66.19% |

The primary 004 minus 002 contrast was **+0.56 percentage points**
(95% interval −2.21 to +3.34). It was +2.17 on uniform starts and −1.04
on mixed starts. The gain over blind was +1.04 points (−1.66 to +3.75).
Repetition versus one match gave +0.04 (−1.08 to +1.17). None of these
comparisons establishes an improvement. Retain the original control.
Reported deltas use unrounded scores. [Paired results](results/scores.csv)

We played 10,368 games from 192 paired openings, two seats and three fits
against UCT 100. Wins score one, draws half. Intervals use the standard
error across opening means after averaging seats and histories. These are
conditional on the three fitted players. The two families also differ in
depth. A difference by family cannot be attributed to opponent choice alone.

### Did the destination really vary?

The blind ablation changes both whether a match exists and where the read
occurs. A stronger retrospective control preserves successful matches and
substitutes the most frequent training destination for each history, slot
and candidate square. Unseen keys retain their actual destination.

| Endgame source | Positions | Changed choices across fits | Improved | Harmed | Unchanged exact outcome |
|---|---:|---:|---:|---:|---:|
| Random trajectories | 7,273 | 524 | 47 | 45 | 432 |
| Frozen matches | 6,771 | 427 | 18 | 19 | 390 |
| Combined counts | 14,044 | **951** | **65** | **64** | **822** |

These are single decisions scored by exact win/draw/loss for the mover,
assuming perfect play afterwards. They are related observations. We
evaluate all three histories on the same boards. Multiple lookups can
change in this control. In the random panel 327 of 751 observed slot and
move keys accessed more than one location. In matches 289 of 714 did.
[Random](results/random-modal.csv) · [Matches](results/league-modal.csv)

## How prevalent is the limitation?

No contradictory signature was observed within either ordinary panel.
All 7,273 random signatures were unique. In matches 6,771 boards produced
6,755 signatures. These data have little power to detect exact collisions.
They do not establish that addressing is rarely important. We measured
multi-action decisions with at most eight empty squares. Approximate
similarity and errors earlier in games remain open.

We also generated independent stress tests by reordering seven legal
placements while leaving the same two squares empty. We kept positions
with both moves legal, without screening for disagreement. All counts
below refer to distinct boards within each population. Groups of identical
inputs conflict if there is no common optimal move. Minimum errors sum the
smallest number of missed optimal choices per signature under perfect
fitting.

| Source | Boards | Conflicting groups | Boards involved | Minimum errors | With all 254 global counts |
|---|---:|---:|---:|---:|---:|
| Random | 17,634 | 10 | 49 | 10 | 0 |
| Frozen matches | 17,305 | 4 | 37 | 7 | 0 |

The 256 selected origins yielded 255 distinct contributing paths after
deduplication. Seven random and four match origins contributed conflicts.
The high-dimensional input includes legal move ids, occupancy, all 254
local firing flags and the frozen score channels from all three histories.
The full-count result is a diagnostic ceiling. It adds all counts to the
signature, without a deployment budget or any claim of learnability.

### Where useful distinctions disappeared

| Extra signals | Random minimum errors by fit | Match minimum errors by fit |
|---|---|---|
| Selected global counts | 6, 5, 0 | 2, 0, 0 |
| Selected first-match lookups | 10, 10, 10 | 7, 7, 6 |
| All 3,840 first-match candidates | 4, 2, 1 | 1, 2, 4 |
| Selected repeated lookups | 10, 10, 10 | 7, 7, 6 |

Both the proposal language and the selection objective limit transfer.
Some useful distinctions survive in the proposed addresses and disappear
from the final 24. But a typical random set of 24 first-match proposals
also barely separates any conflicts. Useful distinctions are sparse in
this proposal distribution. The unbudgeted pool does not solve them all.
See the separate margin columns for distinctions that survive subtracting
the two action signals. A common additive offset cannot change the ranking.
[Random pool](results/random-families-opportunity.csv) · [Match pool](results/league-families-opportunity.csv)

Global counts distinguished the earlier JUDGEMENT example pair in all
three fits. No readout solved both boards. Every arm still selected A8
after the forced A7 and B7 line from 6077. [Regression](results/regression.csv)

**Next experiment.** Keep the 254 tests fixed. Use autonomous rollout
evidence to find recurring cases where similar local inputs favour
different actions. Compare screening for changes in relative action scores
on those cases against the current average visit-loss objective. Allow
both broad counts and directed reads to compete. Reserve fresh histories
and opening families. Do not use these exact conflicts to choose rules.
