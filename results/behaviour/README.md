# ACCUMULATE 009–016 · Can Zero consolidate its historical behaviours?

**A+B kept all 737 entry guarantees and gained six on four new panels.** The player compiled from 896 historical configurations per training history gained four more than A+B and lost one. The net difference of three had a paired 95% interval of −1 to +8. Every additional guarantee had appeared in the older inventory. We found no evidence here of a genuinely new guarantee or of ten successive lossless additions.

[Protocol](protocol.md) · [Audit and intervals](summary.txt) · [Run the compact player](reproduction.md) · [Frozen inputs](freeze.sha256) · [Earlier results](../accumulate/README.md)

## The new qualification

Each count represents a starting board paired with a training history. A win requires success against **every legal defence**. All six histories saw the same four fresh panels of 600 boards, giving 14,400 cases. The examination excluded 7,091,570 previously recorded roots up to reflection. We froze all candidates before drawing the panels, used two proof traversals and kept solver answers outside training. The four panels are now spent.

| Search-free player | Wins | Entry kept | Gains / losses vs entry | Gains / losses vs A+B | Score vs MCTS-100 | CPU per move |
|---|---:|---:|---:|---:|---:|---:|
| Entry | 737 | 737 | — | 0 / 6 | 39.47% | 4.75 µs |
| A+B | 743 | 737 | 6 / 0 | — | 40.47% | 9.53 µs |
| Best qualifying whole rule from entry | 740 | 737 | 3 / 0 | 0 / 3 | 40.24% | 9.54 µs |
| Best qualifying single cell from entry | 738 | 737 | 1 / 0 | 0 / 5 | 39.85% | 9.40 µs |
| Whole rules first, 500 proposals | 742 | 735 | 7 / 2 | 4 / 5 | 40.20% | 9.52 µs |
| Whole rules last, 500 proposals | 740 | 735 | 5 / 2 | 4 / 7 | 39.91% | 9.49 µs |
| Transfer from ten refits | 743 | 737 | 6 / 0 | 0 / 0 | 40.47% | 9.48 µs |
| Archive consolidation | 746 | 736 | 10 / 1 | 4 / 1 | 40.40% | 9.47 µs |

Scores cover 86,436 games per method, with three matched opponent streams, all four-move sequences and both colours. Timings measure thread CPU on this machine. The archive player scored 0.07 percentage points below A+B. Equal-time strength is open. A+B remains the experimental preservation baseline and the shipping one-pass selector is unchanged.

Across the two prospective draws for A+B, it kept 1,465 of 1,465 entry guarantees and gained 19. The 1,473 earlier replay guarantees and 23 gains are separate retrospective evidence. Both prospective draws reuse the six fitted histories. These results address generalisation across boards, with no guarantee of lossless behaviour on later draws or new training runs.

## 009–010 · Does a larger revision transfer better?

The primary test gave each approach seven donor proposals per history, from identical entry parents with the same full training roots and proof cap. For the single-cell comparison, each donor supplied the one differing cell visited by the most parent training proofs or refutations. The learner selected its highest positive training gain with no loss, retaining the parent on failure. A donor can have no effect. Actual execution time varies with the length of each proof.

The whole-rule arm finished two fresh guarantees ahead of single-cell projection. Its paired 95% interval was **0 to +5**, short of the predeclared positive lower bound. Both additional wins came from history 103. With A+B as parent, the two arms tied at 743. With the earlier strict endpoint as parent, they tied at 742. Evidence for a general advantage of whole rules remains weak.

All ten orderings of the original 500 proposals finished with 15,661 training wins. The final routing tables differed in five of six histories. Whole-first accepted five complete replacements and 38 cell edits. Whole-last accepted zero complete replacements and 53 cell edits. The whole-first lead of two on fresh boards also had interval 0 to +5. Six shuffles ended at 742 and two at 740. Every ordering lost two entry guarantees. The shuffles share parents, training roots and qualification boards. They measure order sensitivity and do not supply eight independent replications.

## 011–014 · From historical demonstrations to one executable table

We sampled 128 training failures of A+B per history. Each frozen teacher attempted to prove a win. On successful traces, the compiler intersected all available actions that could reproduce the teacher's chosen moves at each observed routing cell. A cell changes only if its A+B action cannot reproduce those moves. The resulting player must then win on its own, including any consequences of a different specialist taking control. Its deployment table has no board identities or teacher lookups.

**Transfer across histories.** The three, five and ten external refits supplied at least one working isolated patch for 178, 222 and 222 of 768 sampled failures. The ten include two refits apiece from the other five parent histories. They are separately fitted, with shared ancestry and possible behavioural duplicates. We compared the top 12 distinct patches from each source pool under matched full verification passes. Strict qualification accepted three, two and one respectively. All three endpoints matched A+B's fresh guarantee identities exactly. Collecting more teacher demonstrations costs extra.

**Local history.** Each history offered all 896 earlier configurations as teachers. The total of 688,128 attempts included 174,370 complete wins and 5,921 unresolved attempts at the 512-call cap. Of the wins, 95,695 admitted a move-preserving translation in the observed contexts, and 93,502 yielded a nonempty patch that proved the win again. These attempts include repeated behaviours and shared roots.

| Stage | Result |
|---|---:|
| Sampled A+B failures with at least one individually verified repair | 731 / 768 |
| Distinct candidate patches across histories | 1,549 |
| Candidates sacrificing at least one current protected training win | 1,529 |
| Candidates with positive net training change | 72 |
| Strictly accepted | 17 |
| Accepted among 1,342 multi-cell proposals | 0 |

The main obstacle was interference with other strategies. A patch that worked in isolation often mapped other decisions to the same action. Each candidate was tested successively on the current parent. This is a greedy compatibility test. It does not bound the best possible joint assignment or establish the cause of every collision. The archive received a larger proposal budget than the transfer comparison.

The 17 accepted changes each modified one cell. They added 29 training wins over A+B without training losses. No single reset preserved all final training wins. This establishes local minimality under that reset test. The archive was a source of demonstrations, with limited translation into the actions of the current player. We did not measure the full 896-way switching ceiling or find a globally minimal strategy.

The [compiled deltas](deltas.txt) change zero to five cells per history. They reconstruct the 1,248-byte routing table over the existing portable bank. Runtime needs neither the previous 896 players nor a search. Exact table reconstruction is checked during saving. This is a compact substitution in the consumer, with no change to Knotrail's engine or storage format.

## 015–016 · What survived, and what was new?

For each future study report **retention** against a named parent, **recovery** relative to the historical inventory, **discovery** with its inventory scope and **composition** against the executable components separately. Composition can overlap recovery or discovery. Always report gross gains and losses by capability identity before summarising the net result.

* **Retention.** The archive kept 736 of 737 entry guarantees and 742 of 743 A+B guarantees. It retained 590 generation-100 wins, compared with 586 for entry and 587 for A+B. The longest run of accepted revisions with at least one fresh gain and zero losses each was one across all tested paths. An unchanged transition breaks the streak.
* **Recovery.** All ten archive gains relative to entry were already winnable by at least one of the 896 same-history configurations. The four wins beyond A+B came from three transitions in histories 102, 2 and 3.
* **Discovery.** Zero observed archive gains were absent from the inventory. The audit additionally checks external refits, previously accepted tables and individual components. The inventory is finite, so a future unmatched win would establish first observation within that scope.
* **Composition.** Zero archive gains were beyond all of entry, H, A, B, generation 100 and the five specialists running individually. Their union is a diagnostic comparison. No inference-time oracle was used.

The [transition ledger](summary.txt) identifies the exception that matters most for retention. In history 1, archive proposal 42 changed cell 693 to action 6, the second specialist. This gained five training wins without a loss, then lost one fresh guarantee with no fresh gain. The other 13 accepted archive transitions left the tested guarantee set unchanged. We kept the frozen result intact. Selecting a rollback on these panels would consume them for model selection.

A useful next test would hold the teacher demonstrations and proof budget fixed, allow private combinations of conflicting patches before acceptance, and compare with the present greedy test on another independent population. The 1,342 rejected multi-cell candidates make this an empirically motivated question.
