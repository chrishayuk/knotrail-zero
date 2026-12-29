# What can the learned override preserve?

This is a retrospective mathematical argument about the interpreted program. It makes no assumption that the student has inferred or proved the argument. Neither the argument nor its checks are available to the learner.

## Claim

On any reachable nonterminal board of standard 7 × 6 Connect Four, an otherwise unchanged stateless deterministic Direct policy with the certified prefix keeps every forced win it had without that prefix. Opponents can choose **any** legal reply. A one-rule prefix classified as `finish` is sufficient for the same claim. Only the specific predicates and order below are certified.

## Reading the fitted program

The primary's observations include all roles and all counts over the spatial sets returned by the absence miner. Its [learned list](gate-spread-0.txt) has exactly two rows. For a candidate landing cell, address 498 counts incident sets with three of our pieces, zero of theirs and one legal free cell. Address 246 reverses the piece counts. Each field is clipped at three. The learnt category mask 14 accepts 1, 2 and 3, so a single matching set suffices. The first matching row returns one of the matching actions, breaking ties to the left. If neither matches, run the **same** original policy.

The [checker](../../scripts/represent2_certificate.py) compares the spatial placements decoded from the diagnostic model to all 69 length-four horizontal, vertical and diagonal segments of the game. It derives the two central address identities from the field enumeration, the stored relation arity and the histogram order. It also checks the local predicate on 69 × 4 × 64 labelled cases and the independence of legal landings in distinct columns over 1,512 ordered column and height cases. The role-count interpretation is conditional on the documented interpreter semantics. A separate array-based [reader](../../scripts/represent2_replay.py) reconstructs the primary from boards and the actual serialized weights.

## Argument

Let the unmodified policy guarantee victory from a given board. Induct on the number of free cells.

1. If the first row fires, any action it returns completes a winning segment immediately. The game ends.
2. Otherwise no legal move can win immediately, because every such segment is represented. If the second row fires at column c, the other player could win by using that landing. A move at a different column cannot affect its accessibility or remove any of the opponent's three pieces. The opponent can therefore win on the next turn. The only possible winning action is c. Two different required columns would contradict the premise that the original policy guarantees victory. Hence when the second row fires, the program must make precisely the action of the original winning policy.
3. If neither fires, the original action executes. In both continuing cases every legal defence leads to a position where the original policy still guarantees victory. There are fewer free cells, so the induction applies. If there is only one free cell, a guaranteed win must already satisfy the first case.

The same reasoning works if only the first rule is installed. No empirical sample size upgrades an arbitrary learned list to this property. A reversed order, partial catalogue, different score table, dropped controller state or a different game needs a new argument. In particular, a comparison between the primary and the older local refit changes many weights and is **outside** this guarantee. The claim does not cover learning dynamics, improvements against fallible opponents, or a particular policy's choice among equally successful actions.

## What changes when a rule filters the available actions?

The two-ply outcome learner inferred one more predicate in each history. At field 240, category mask 1, the selected action has a **zero** count of sets at the cell immediately above its landing with three opposing pieces and no currently available cell. Inspect [the induced list](depth-307051-2-spread.txt) and the [separate interpretation check](../../scripts/represent2_filter_check.py). This check decodes the address and tests 12,656 local cases with a possible landing below the distinguished cell.

Suppose the first two rules do not fire. There is no current immediate finish for either player. Making a move adds one of our pieces and removes no opposing piece. All the opponent's previously legal cells apart from our chosen landing stay legal. No previously legal cell can become an immediate winning landing for the opponent, because our new piece cannot complete an opposing line. The only possible newly legal cell is immediately above our landing. It becomes an immediate winning reply exactly when the extra predicate excludes our action. At the top boundary no cell is exposed, and the count is zero. Consequently an action that wins against every reply **must** pass this filter.

If a winning action already has the highest incumbent score, keeping it in the eligible set and preserving the scoring and tie order preserves that action. If the predicate has no eligible action, the filter falls back to the original player. This gives the induction from above again. The proof requires the filter semantics. Returning the first eligible action can replace the highest-scored winning move with one that loses later. A learned predicate can be perfectly accurate at rejecting unsafe actions while being insufficient to choose among the rest.

For the recovered programs, the ordered sequence of filters is the one-predicate, two-predicate, and three-predicate program (training horizons one, three, and two respectively). Relative to the same fixed fallback they preserve all prior guarantees at each extension. This order describes an inclusion relation checked after fitting. It is not a prospective continual-learning run. The checker covers these particular lists and the stated rules of the game. It provides no certificate for a different learned prefix.

A corollary applies to single decisions measured by exact win/draw/loss. An immediate finish has maximal value. If the opponent could finish, every action other than covering that landing loses unless our first predicate could already finish. With multiple opposing winning columns and no finish all actions lose. In the third predicate, every rejected move loses immediately. Restriction preserves a previously selected admissible move, including its deterministic tie order. If it has to replace a losing move, no legal action has a worse outcome. Thus exact outcome quality at any given board cannot fall under the certified filters. Game score against an imperfect player is a different endpoint. For example, two game-theoretic losses need not be equally easy for a particular adversary to convert.
