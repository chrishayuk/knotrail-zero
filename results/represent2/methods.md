# How the representation is acquired

These experiments live in the Zero repository. No graph engine, language project or other research repository supplies a discovery algorithm. The research examples use the existing game and RNG utilities. They use a separate file format and have no path into the competitive player.

## Evidence and separation

Start at 0cb3420. The supervised comparison uses the [earlier stream](../represent/protocol.md) byte for byte. It contains 35,691 original decision occurrences and their mirrors, from 3,072 games split across three histories. All actions marked optimal beat every inferior action in the ranking loss. Each board has unit total weight. Boards where every legal move has the same W/D/L outcome have no comparisons. The original held-out panel of 3,581 consequential decisions serves as development evidence here. This reuse matters when interpreting small improvements. We used the same held-out boards to choose between new architectures.

The neural diagnostic uses the archived 32-channel three-block training procedure and a new seed. It gets the same rows in the same file, the same mirrored augmentation, action masks and per-board squared hinge objective. The representation, optimiser, exposure order, number of passes and cost differ. No neural output enters any non-neural fit. The two new autonomous transfer streams use separate files and seeds. Their teacher sees the game and the frozen Zero Guided player only.

## Discovering the relationship

One input to the miner is the last available board per game. A colour's set of occupied cells only grows along a trajectory. The final sampled board therefore suffices to check whether a same-colour subset has ever appeared in that game. Each board provides two occupancy planes. The miner does not get moves to imitate, labels or rewards. The original corpus is selected using consequentiality. Random replication removes that selection.

The hypothesis space consists of arbitrary unordered subsets of two through six distinct cells, independent of orientation and location under translation and left-right reflection. There is no supplied target size within that range, direction, contiguity requirement or win mask. For each subset, count complete occurrences over all placements. Among absent combinations, compute the number of occurrences of every possible one-member deletion, then take the minimum. A symmetric template can count the same placement twice in this statistic as both directions of role assignment are scored. The score is support for a pattern, **not a count of independent games**.

[Corpus and support statistics](discovery.csv) · [Raw results](mine-full.csv) · [Replication](replication.csv) · [All legal choices on fresh trajectories](endings.csv)

The support floor of max(32, 10% of the sampled game count) was chosen after inspecting the first counts. It is then locked for new data. The orbit counts include all candidates. The files keep at most 64 missing patterns per size. No retained list is truncated at the support floor. An independent Python interpreter uses one board-set integer per colour location. It enumerates all individual two- through four-cell subsets, canonicalises them and checks the exact missing set. It separately rechecks the reported role counts for every stored example up through arity six.

The independent random replication tests the same statistical criterion on three further sets of observations. It draws uniformly from legal columns, with exclusions at the sixth ply for reserved and assessment starts. A separate grid referee checks every legal placement from ply six onwards on 4,096 further games. Here the test is creation of a line by the mover. A full-board draw is negative. Only the audit uses the game's terminal predicate. Observational absence alone would also be consistent with a behaviour policy that avoids these shapes for unrelated reasons.

## Executing a learned relationship

The Direct evaluator receives the board and current legal landing locations. It never tries a successor, calls search or checks a terminal result to choose an action. Input planes are own pieces, other pieces, empty squares and legal landings. The relative control sees a seven-by-seven neighbourhood relative to each proposed landing, padded off board. Raw controls keep occupancy and landing as separate channels. The absolute control sees fixed board coordinates and one-hot proposed column and row. Wide and whole increase the observation radius from three to four and six.

The discovered sets are translated across the board and mirrored, deduplicating identical placements. These form a hypergraph. Each instance is assigned a histogram of the number of pieces of each player and the number of current legal landing cells. We also include the marginal ignoring landings. A cell receives the count of incident instances in every histogram bin. Counts clip at three to use the same four-way tables as the raw observation control. The bin vocabulary uses all possible counts for the learned size. No bin has a prescribed score.

| Arm | Additional inputs |
|---|---|
| pool | Only the incident counts at the proposed landing, no raw cells |
| center | Raw cells and the incident counts at that landing |
| spread, extended | Include counts at all offsets up to one or two cells from it |
| independent | Give each learned shape family its own counts, pooling translations and reflected placements within that family |
| shuffled, noise | Keep edge sizes but randomly relabel the vertices once or independently for each edge |
| contest | Include counts over other legal actions and global histogram totals |
| links | Pair incidences. Count an edge touching the proposed cell and a different edge meeting it at another empty cell. Group by both role-count histograms and current availability of that intermediate cell |
| joins, mixed | Add those paired counts to spread or contest |
| duel | Score an ordered pair of proposals and subtract the reverse. Sum margins against the other proposals |

Each greedy lookup chooses its inputs one by one to explain the current ranking residuals on a contiguous block of up to 6,144 action rows after shuffling boards. The complete stream then fits all leaves. The random input control chooses distinct fields at random and keeps the same supervised leaf fitting. Joint refitting takes block steps for fixed readout addresses. Each step majorises the squared hinge objective using twice each action's weighted pair degree plus ridge penalty. The program asserts descent after each sweep. Every comparison includes the initial and refitted readout. Sharing averages scores after aligning the two orientations, preserving the original leftmost tie rule. The non-equivariant random graphs require a second observation pass for reflection.

Conditional trees instead sample 12,288 action rows and consider up to 192 fields per node. They try all binary partitions of four field values. Only one branch executes. Lists continue splitting only the larger branch. The same refit applies to the resulting partitions. The separate early-return program greedily selects reflection-invariant predicates. A rule succeeds on a board only when **every** matching move is acceptable. A hit takes the first matching column. Residual refits omit all covered boards. These lists have a minimum of 80 oriented occurrences and at most 16 clauses.

## Capacity, organisation and verification

The depth experiment regenerates a scratch variant of the previous hash-locked source. It disallows an input whose depth would exceed the specified limit. Both endpoint tables and refits must reproduce their original bytes. Depth includes the first board-reading table. Interventions with mode 256 keep the original scores and erase all outgoing signal codes. They measure dependence inside the fitted model.

For a table learner, identical address vectors force identical scores. The single-orientation diagnostic collapses each such class within a board to the earliest column. A board with no acceptable representative is impossible. To contradict each other, two individually feasible boards must force each available acceptable representative of one below a choice of the other, with no tie ordering making both legal. A disjoint collection of such pairs and impossible singletons bounds the maximum from above. A separate integer mistake-driven fit adds one to leaves on a preferred representative and subtracts one on the best rival. We check complete snapshots on every original action, including deterministic ties. These achieved counts are lower bounds. Only matching bounds establish an exact maximum. Distinct addresses alone imply no feasibility guarantee. There is no export of capacity-test weights.

The compact player greedily factors repeated pairs of field reads into common base-four address instructions, allowing reuse of already factored expressions. Reordering the readout axes preserves the original leaf. Dense and bitmap-sparse encodings compete for each table. The exact path checks every original address against its remapped score bits. The separate 8-bit path rounds to a signed integer with a separate scale for each table and can change decisions. Storage on disk excludes in-memory indices, scratch views and general interpreter code. The number of joins is a static operation count. CPU measurements include constructing observations, evaluating learned programs and choosing a legal move.
