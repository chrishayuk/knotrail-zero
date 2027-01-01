# What the graph learned

## Where the boundary lies

This experiment adds operations to a research executable in Zero. It uses the existing Knotrail library. Rust supplies observation encoding, the language of displacements, masks, repetition, optimiser, scoring operations and the loop that opens, branches and admits commits. Python schedules comparisons, supplies lesson columns, exports terms and checks experiments. The acquired graph determines the active predicates, their dependencies, the scoring path, the next proposal and the private loss. The match player is an exported Rust interpreter. It makes one decision from the current position without visiting a successor. Competitive play measures that interpreter. Separate parity tests check its agreement with the stored programme.

| Address | Role |
|---|---|
| 1, 2 | Two occupancy columns, ordered by side to move for policy examples |
| 300–307 | The eight inherited learned mark operations |
| 501–504 | Flat legal moves, row lengths, fixed parent scores and visits |
| 506 | Frozen earlier PERSIST implementation for the historical comparison |
| 507–509 | Chosen mask, observations at candidate moves and current scores |
| 510 | Propose an ordered group of terms from residual evidence and available dependencies |
| 511 | Score a revision on private games |
| 512–514 | Experimental branch type, private split and revision counter |
| 742, 800–807, 743 | Derive a direction table, address its individual rows, then execute closure |
| 1000 onward | Even addresses are learned terms. Following odd addresses apply their signed contributions |

See [the proposer and revision loop](consume.rs), [spatial observations](observer.rs), [discovery](induction.rs), [direction operators](relations.rs), [checkpoint extraction](slice.rs) and [player](live.rs). Addresses are local to a programme. Identify a result with a repository, stream, branch and pin as well as a node number.

## How an acquired term changes a later proposal

The move learner starts with 48 single tests and 1,008 pairs on different sampled sites. It considers the current score residual against the visit distribution. A probe counts matching orientations. The eight orientations are rotations and reflections. An adjustment can be gated by an earlier term. The reuse branch adds 256 candidate gates once it has a library. A separate branch draws the same number of gates from the original single tests. These are deterministic samples of the larger possible spaces. Neither branch exhausts its space.

In a round the graph proposes up to eight terms. The driver constructs three private graph alternatives at different step sizes. It compares held-out visit cross-entropy with the starting score. It keeps the first strict minimum, or advances just the counter if no trial improves the parent. Every trial has an address of the form `private/branch/round/index`. The current score and the proposal inputs are rewired together on acceptance. The qualifying games remain private to the learner, so successive selections can overfit them. External positions and opponents stay out of the graph. The lesson archive contains visit counts from autonomous search. No solver evaluation supplies an update.

To inspect an actual dependency, open [the two decisions](decision.html). Stream 1 of the fresh promoted fit uses 1014 → 1024 → 1044. The incoming edge is real. The downstream test is also redundant on this domain. [The algebra audit](simplify.py) gives each square of an abstract 8×8 board its possible local states, with all aliases of the same sampled square constrained to agree. The check asks whether a dependency can be removed and whether a term is proportional to any ancestor. This is a check of these features on this board size. It is not a global minimisation of the programme.

In this example 1014 tests the boundary. The gated diagonal observation at 1024 has possible counts zero and two. A fourth step along a cardinal axis points off an eight-wide board in exactly one of each pair of opposite directions. Reflection doubles those two matches. The final gate therefore supplies four when 1024 is active, zero otherwise. For scoring, 1044 can be folded into 1024 by replacing 33,656 with 33,656 + 2 × 27,763 = 89,182 in millionth units. The [actual edit](fold.py) keeps the library entries visible for further discovery. Removing a scoring weight and deleting the discovery primitive have different effects on the graph.

## How previous knowledge changes what can be learned

Given snapshots from legal histories, each occupied square has a first observed ownership change or no such event in the remainder of the game. The positive examples record the location of the placement at that first change. The supplied language groups these by reduced relative direction. It can test for an empty square along that direction and classify the eight neighbours relative to a target. Neighbour categories distinguish outside, empty, same owner, other owner and the two marked variants. The learner builds allowed sets of categories from the observed examples. The representation admits combinations never observed together. A disc can receive a new mark when none of the learned possible change explanations applies. The iteration operator retains all earlier marks and reruns the same tests until no mark is added.

We supply the witness language, the use of first changes and the iteration operator. The data determine the compatible directions, their local conditions, and whether the new table passes the private test. In particular, whether an unobserved event really is impossible does **not** follow from its absence. One observed counterexample vetoes a candidate for new claims. An unchanged empty prediction can score zero observed errors while doing nothing. See [the crossed interventions](disentangle.py) for the difference between acquiring with a seed, running with a seed and blindly repeating an unqualified proposal.

## External certificate for the recovered table

The certificate concerns the selected table and the decoded operator. It was produced after acquisition. The checks are intentionally outside the learning executable.

1. A first future flip requires a placement on a ray through the target. That square must be empty now because occupied squares never become vacant. A neighbour on the other side must exist. It cannot be a permanently same-coloured neighbour. Such a neighbour would have to flip too for the target to change. A neighbour towards the future placement must either be the empty placement itself or be unmarked, because every intervening disc must flip with the target. All remaining neighbours are unrestricted.
2. Start with no marks. Assuming all marks so far are sound, these are necessary local conditions for a first flip. [The audit](certificate.py) checks that every locally allowed category is included by the learned row for that direction, target and placement distance. It checks 35,644 memberships, all eight directions and the empty-ray condition of the interpreter. Row tests are conjunctions of independent memberships. Thus an actual first change would have a witness. Its absence justifies a new mark under these premises. Induction covers repeated rounds.
3. Adding marks cannot enable an extra witness in the selected table. This follows by checking that any permitted marked category is also permitted unmarked. The inflationary operation is monotone. Iterating it from the empty set gives the least closed set.
4. For arbitrary occupancy and colours on 8×8, the external SMT query asks for a closed set that omits any inherited prediction at each successive node 300–307. Each query returned unsatisfiable. In particular the least closed set already contains the inherited predictions. Starting the same iteration with the inherited marks therefore gives the same limit. This justifies dropping those input edges in the compact checkpoint.

This is a mathematical argument about the decoded predicates, combined with checks of the representation and separate implementation parity tests. It neither proves the correctness of the machine code nor completeness for all permanent discs. The unsatisfiability checks concern 8×8. The [size experiment](scale.py) tests the same table with a separate variable-size interpreter.

## What survives saving

The original repositories preserve earlier trials. The [small checkpoint](slice.rs) traverses dependencies from the proposal and private qualification nodes. It replaces the seed edge with the empty mask and retains the acquired direction rows, current programme, training examples, scores, visit evidence and split. This makes learning from the same lessons reproducible after shutdown. An updated curriculum requires an external source of fresh examples, legal moves and base scores. The compact file deliberately leaves out the historical discovery search and rejected branches. It is not a disaster-recovery copy of that history.
