# When should an old computation influence a move?

28 December 2026 · Connect Four · RETENTION-003 through RETENTION-007

The strongest match result came from averaging the move policy **and** the position evaluation. The average beat both endpoints in each of three follow-up runs. It still gave up 88 of 207 newly correct decisions. Conditioning individual historical patterns on a learned observation changed many answers but produced no clear advantage over ordinary patterns.

These are the three 30-generation runs with **300 simulations per move**. The [bounded rehearsal experiment](../rehearsal/README.md) separately continues three mixed-start policies and evaluates them without search. The scores in the two experiments have different opponents and meanings.

## RETENTION-003 · Separate drift from new patterns

The earlier player is generation 10. In run 2 generation 9 and 10 have identical models. The later player is generation 30. Every earlier policy template and birth generation matched the corresponding entry in the later policy. The policy grew from 128, 216 and 200 terms to 328, 368 and 376. This check concerns the move policy only.

Keep the late position evaluation fixed. Vary the weights of the earlier policy terms and independently turn the additional terms on at their final weights. Each cell below counts double threats made out of 300 on the original open set.

| Earlier weights | New terms | Run 1 | Run 2 | Run 3 | Mean | Mean on another 300 |
|---|---|---:|---:|---:|---:|---:|
| Original | Off (swap) | 256 | 255 | 252 | 254.33 | 258.67 |
| Final | Off (drift) | 211 | 178 | 203 | 197.33 | 205.00 |
| Original | On (added) | 216 | 239 | 238 | 231.00 | 232.33 |
| Final | On (late) | 188 | 184 | 199 | 190.33 | 193.67 |

Both changes independently reduced creation in every run on both sets. Weight drift had the larger mean effect. Their effects overlap. In run 2 adding terms **after** drift actually recovered six open double threats. This experiment separates the effects on play. It cannot tell us why the weights moved.

On the fresh set the final players missed 319 of 900 opportunities. In 200 cases the solver still found a win after their chosen move, in 23 the win was lost and 96 were unresolved. A missed fast win and a lost game have different consequences.

### Do the three players forget the same things?

A separate sample of 1,793 solved positions gave the following counts. Correct means preserving the game-theoretic value with the selected move. The sample differs from the earlier 1,793-position investigation.

| Run | Earlier correct | Final correct | Earlier answers lost | New answers acquired |
|---|---:|---:|---:|---:|
| 1 | 1,550 | 1,526 | 93 | 69 |
| 2 | 1,570 | 1,538 | 102 | 70 |
| 3 | 1,567 | 1,542 | 93 | 68 |

All three final players failed on **117** common positions. They chose the same wrong move on 48. On 71 all three earlier players also failed. Just **five** positions went from right to wrong in all three runs.

For scale, independently shuffling each final player's errors within groups matched on solved value, four-ply age band, legal move count and number of correct moves would give 18.3 shared errors in expectation. For each group the expected count is the product of the three error counts divided by the squared group size. The excess was already present early (110 shared versus 13.8 expected). Common blind spots deserve investigation. Unmeasured difficulty, shared representation, search and common evaluation random streams could all explain overlap. These counts do not establish a training bias or a universal accuracy ceiling.

## RETENTION-004 · Is averaging better than stopping early?

Average corresponding weights at 50%, taking absent terms as zero. The full average includes the union of evaluation templates and the mean bias before the output nonlinearity. The policy midpoint alone keeps the final evaluation. All games use equal simulation counts, with both colours from each sampled four-move opening and half a point per draw. Execution time and value term counts can differ.

| Player | Initial vs early | Initial vs late | Follow-up vs early | Follow-up vs late |
|---|---:|---:|---:|---:|
| Policy midpoint | 47.44% | 51.89% | — | — |
| Full average | 51.94% | 57.89% | **53.02%** | **55.93%** |
| Recent context | 47.33% | 49.39% | — | — |
| Replay | 49.50% | 52.61% | — | — |
| Context with replay | 49.06% | 51.61% | 49.97% | 51.13% |
| Ordinary growth with replay | 49.28% | 50.61% | — | — |

The [initial matches](matches.txt) used 150 opening pairs per seed and opponent, stream 654432. The [follow-up](repeat.txt) used 500 per seed and opponent, stream 654433, for two selected players. The streams may contain overlapping openings. Follow-up full average scores against early were 53.00%, 52.45% and 53.60%, against late 57.25%, 55.25% and 55.30%. The same training histories and fixtures are reused. Three training seeds and one follow-up stream give limited precision. The observed match advantage has yet to be qualified at equal time.

## RETENTION-005 to 007 · Conditional influence, protection and replay

For each historical policy term, consider only moves where it fires. Compare teacher visit share with the midpoint policy's predicted probability. Learn one nearby observation that best separates those residuals by reduction in squared error. Each side must have at least 64 active moves. The possible observations are own piece, opponent piece, empty or outside the board within three cells of the move on each axis. Add the 24 highest-ranked distinct intersections with the original patterns. Their learned weights adjust the parent term only when the observation holds. All features come from the board. There are no tactical labels in training. This tests one local condition per term. A selector using the whole board or choosing between complete historical evaluations remains open.

Each refit starts at the policy midpoint with late evaluation. Search targets come from 600 games per period generated by the preceding holders (9, 8, 9 respectively and 29), using the original self-play settings with 300 simulations. Refit weights with four Adam passes on 8,192 recent examples or 4,096 historical plus 4,096 recent. Ordinary growth adds 24 templates on the same mixed sample, matching parameter count and fit passes. Feature discovery and evaluation costs differ. Protection restores and freezes the 72, 125 and 80 early weights whose individual removal reduced historical teacher support on held-out examples. Those examples inform selection, so their [fit scores](fit.txt) are diagnostic.

| Player | Solved with search | Solved direct | Fresh doubles / 300 | Old losses recovered / 288 | New gains lost / 207 |
|---|---:|---:|---:|---:|---:|
| Earlier | 87.14% | 67.80% | 263.67 | 288 | 207 |
| Later | 85.63% | 65.57% | 193.67 | 0 | 0 |
| Policy midpoint | 86.63% | 67.74% | 228.00 | 116 | 50 |
| Full average | 86.80% | 67.74% | 232.00 | 154 | 88 |
| Recent refit | 86.11% | 65.64% | 202.67 | 95 | 41 |
| Recent context | 85.74% | 65.98% | 202.67 | 100 | 51 |
| Replay | 86.48% | 66.76% | 241.67 | 130 | 61 |
| Context with replay | 86.39% | 66.72% | 242.33 | 124 | 70 |
| Ordinary growth with replay | 86.71% | 66.82% | 243.33 | 131 | 60 |
| Protection with replay | 86.58% | 66.98% | **247.00** | 136 | 76 |

The first three metrics are seed means. The last two pool seed-position pairs and use search. Relative to plain replay the conditional model gained 67 solved answers and lost 72. Against ordinary growth it gained 70 and lost 87. Both conditional fits lowered recent imitation error in every run relative to their plain controls. Neither established better retention. Protection with refitting has different behaviour from directly overwriting weights in the [15-generation experiment](../retention/README.md).

The next test should compare selectors trained on **disagreements between both complete players** against the full average. Evaluate both the newly correct and previously correct subsets, common failures, collateral losses, direct decisions, and equal-time matches. Keep solved labels outside fitting and selection.

## Reproduce and audit

Run `python3 scripts/context-audit.py` at the repository root for the saved results. [Assessment](assessment.txt) includes answers lost even where both endpoints were correct and answers gained where neither was correct. [Questions](questions.txt) and [answers](answers.txt) retain position keys, counts, chosen moves and success bits. [Frozen players](models/) include both endpoints.

For a new run, `scripts/context.sh 8` rebuilds and replaces these outputs. It reads the original text exports in `work/c4-long-{1,2,3}/gen-G.model`. To regenerate those prerequisites in an empty workspace, follow the training and export commands in [full-loop.sh](../../scripts/full-loop.sh) with each seed, 2,000 games, 300 simulations, 30 generations and the corresponding text destination. Only seed 1 has the reference digest fixture.

The fresh assessment streams 641007 and 641008 exclude refit and holdout roots and the original open double-threat set, including reflections. The full original training histories were not filtered. This is an open diagnostic. The reserved sealed benchmark remains unused.
