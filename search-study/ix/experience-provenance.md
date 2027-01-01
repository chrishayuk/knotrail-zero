# A sixth relationship for Knotrail Learn

An observation can support a proposal and also be a consequence of a much earlier proposal. Retain both links. In Othello the move that takes us to the next board can differ from the move receiving the most visits in the teaching distribution.

| Relationship | Question to answer after reopening |
|---|---|
| Execution | Which activations or scores did this computation read? |
| Acquisition | Which proposals and evidence led to its construction? |
| Qualification | What comparison allowed it to survive? |
| Promotion | Which earlier computations could serve as parents? |
| History | Which revision preceded this one, including rejected branches? |
| Experience | Which policies generated and selected this evidence, and what alternatives were available? |

## A trace through this experiment

Start with a receipt in `results/{method}-{history}.gz`. Each lesson links its recipient pin and term hash to a generated or replayed stream. A generated stream identifies the panel by hash. The panel contains the evolving recipient, frozen entry, flat alternate and base scorer. The four possible paths are current, random legal, base, and one random placement followed by current. The first and fourth depend on the current policy. A selection by the recipient does not imply that it made every move. For each start the receipt includes all four continuations, their descriptors, selection index, optional scores, a pool digest and the selected path's teaching records. Recover the policy and seeds from the locked method, lesson, start index, panel and rules. A route is a sequence of placements with implicit forced passes. The visited state is represented as two unsigned integers relative to the side to play. Each teaching record holds the played move, those integers and ordered pairs of legal moves and visits. The teacher does not choose the trajectory.

Replay records refer to the archived VIII course and generating revision separately from the consuming revision. The archived evidence is immutable. The recipient learns on a fresh native block from the inherited terms with its own qualification data. The previous receipt digest preserves continuity across those blocks. The experiment stores reconstruction material and pins. A native database is temporary per lesson.

## Intervention contract

For a fixed observation, keep a content identifier and a separate occurrence identifier. The latter binds generator revision, environment, random stream, decision step, selected path, challengers, alternatives and selection policy. Multiple occurrences may reference the same content. A lack of occurrences is not proof that a situation is impossible.

* **Disable** changes execution within a fixed lineage. Preserve the distinction between suppressing a score and removing an activation read by a child.
* **Replay** consumes the recorded stream in order after branching. Pin the teacher targets, qualification sets and optimisation seeds.
* **Regenerate** creates a new stream under the edited policy with matched initial conditions and random streams. Record fresh occurrence identifiers even when the boards coincide.
* **Restore** specifies a complete revision or a checkpoint and a suffix to replay. Reattaching a node alone is a different intervention.

For a regression fixture use [position 296](../viii/README.md). History 9 imports source 1370 as 4218. Its zero coefficient leaves a condition available to child 1228. On the G2, F8 continuation the restored revision and full replay choose D2. Attaching the condition after refitting chooses A4. A single numeric importance or a single undo operation loses that distinction.

These are recommendations for a future interface. Only the Zero research record implements the experiment here.
