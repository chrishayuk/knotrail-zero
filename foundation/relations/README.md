# Seven replies

**Six new guarantees against the tested predecessors. No competitive qualification.** Two questions gave different answers. Can the player put together a strategy that its predecessors fail to execute? Yes, on selected positions. Can its ranking machinery reliably improve the player? No.

[Try to beat both strategies](Challenge.html) · [Executable notebook](Relations.ipynb) · [Protocol](PLAN.md) · [Controls](CONTROL.md) · [Reproduction](RUN.md)

## How to see the difference

On board 3,289, the earlier player chooses column 5. It could win with perfect play, but one legal defence holds it to a draw. The new player starts in 3 and can finish all 79 continuations. Of these, 44 end on ply five and 35 on ply seven. Try defending in 3 and then restart and defend in 4. Zero follows different arguments. These are zero-based examination IDs with one-based displayed columns.

In fit 3 the first reply selects one of four possible rules. Withdrawing the grant for **any one of 0, 1 or 3** breaks complete coverage and the player returns to column 5. No single source proof supplied all three essential patterns. Withdrawing 16 leaves all lines intact. Reopening the earlier revision restores them after each cut. This is a dependency in this compiled programme. It does not imply there is only one winning strategy. The random control in this fit also finds 3.

On board 4,871 both choose 3. The student can subsequently lose. The conditional player wins all 55 lines. Removing 9 transfers two replies to 12. The first move stays the same. The previous ABSTRACT player diverges from the student's losing line, so this second example is **not** counted among the six.

## Strategic track

The exposed 109 repairable decisions admitted 39 quiet starts by 11 attacker-side plies, including 31 that required different follow-ups across defences at that horizon. The corresponding figures by seven plies were 16 and nine. Humans chose a limited seven-ply language. No full search tree is stored at a board address.

* Learn's earlier 13 sufficient immediate-win clauses generate the 69 distinct lines. Humans supplied gravity, the quiet-start condition, short fork and stacked finish, one forced block before a fork, defensive guards, and a union test over landing masks.
* Zero extracts role equality from autonomous proof branches, keeps up to two signatures per polarity, depth and distinct column count by source proof support, and binds these to possible columns. It can join material from separate sources. Branch roles exclude a defensive landing in a named tail column. This simplifies the predicates and misses some valid tactics.
* The native graph retains ordered variables, exact proof and reply references, bindings, flags, and individual grants. Compilation expands signatures into assignments. At decision time the matcher joins gaps and landing offsets on the observed board, including masks for dangerous or helpful replies. It does substantial fixed tactical work. It creates no successor boards, enumerates no reply trajectories and invokes no solver. Only a real opponent move dispatches the next branch. A veto excludes the incumbent and confers no guarantee on its replacement.
* An independent array-grid referee expanded every certified branch on the decision panel and logged game commitments. It checked 8,589 distinct branch records and 322,423 terminal checks, counting overlapping paths more than once. The recorded examples also have exact independent prefix coverage checks. These checks certify observed uses, not arbitrary unseen input.

### Coverage and counterexamples

Among 8,192 new boards the union across builds of ABSTRACT's positive root certificates covers 1,113. The conditional bank covers 238. They share 159, leaving 79 additional certificates and 1,192 in the union. This counts availability. There is no deployed combined player. Replacing the old bank alone would drop 954 earlier certificates.

Post hoc, play the frozen student against every defence on the 238 positions, with a limit of 2,000 student calls per position. It already wins 224, six are unresolved and eight have a terminal counterexample. Replaying the exact opposing sequence against all six QUIET combined and all six ABSTRACT composed policies also produces the same loss or draw on **1,614, 2,437, 2,863, 3,289, 3,598 and 7,026**. All six new fits certify five of these and four fits certify 3,598. This covers these specified predecessors only. Only 7,026 required a better perfect-play opening grade among the eight counterexamples. Scoring the first move alone misses the gains. The old and new tests differ in the scope of their certificates.

## Competitive track

The 8,192 multiple-admissible positions at 8–19 stones include 726 mistakes, 648 beyond the earlier win-or-refute bound through 11 attacker-side plies. The diagnostic uses independent solver win/draw/loss grades. Acquisition uses only the prior autonomous search tapes and frozen player. Whole board identities including mirrors exclude training, previous panels and the 23 shared diagnostic failures including 401. The six-stone prefix is unseen in the combined teaching and proof sources on 2,447 positions, including 219 errors. The remainder test new positions rather than new origins.

Six fits learn integer weights over absolute features, relative marks, heights, and pairs near a proposed landing. Shared-feature similarity uses a support-shrunk sum of teacher residuals. The hierarchy uses differences between actions on seven intermediate estimates, including shallow and deep teacher value and large positive and negative outcomes. It learns quantile interactions on four-fold out-of-fold predictions grouped by six-stone origin. A fifth fold selects the intervention threshold by teacher agreement. This grouping does not remove any inherited exposure in the earlier student or in the original experience generator. Human-supplied feature families and regression are Zero experiments. Learn did not invent this ranker.

| Arm | Improved / worsened decisions | Game score against frozen student | Paired 95% interval |
|---|---:|---:|---:|
| Conditional bindings | 36 / 0 | 50.49% | 49.99–51.00% |
| Observed columns and mirrors | 24 / 0 | 50.40% | 50.06–50.75% |
| Random signatures | 29 / 0 | 50.73% | 50.16–51.30% |
| Short endings | 30 / 0 | 50.39% | 49.93–50.85% |
| Exhaustive within template | 42 / 0 | 50.55% | 49.99–51.10% |
| Absolute | 4 / 42 | 50.00% | 49.78–50.22% |
| Low-order relative | 4 / 22 | 50.03% | 49.91–50.14% |
| Shared-feature similarity | 0 / 8 | 50.00% | No opening variation |
| Cross-fitted hierarchy | 6 / 24 | 50.01% | 49.93–50.10% |

Decisions sum six builds on the same boards. Conditional improvements cover six distinct boards, random seven. The matched random control selects arbitrary signatures with the same slot counts, polarity and depth, retaining the supplied proof operators. It is not random play. The physical control includes all observed assignments and their reflections. The observed difference between conditional and random was −0.23 points [−0.55,+0.08]. Proof masks changed 1,658 choices, including 1,622 grade ties. There were 165 selected positive applications requiring more than one essential rule ID, including repeated boards across fits.

The hierarchy changed 130 choices and made 100 neutral changes. On unseen origins it gained two and spoiled 11. It repaired five cases outside the bound. Forced replacement made 2,513 better and 12,162 worse choices. Allowing any positive margin scored 39.48% for absolute, 40.48% for relative, 36.65% for overlap and 50.04% for the hierarchy. Thresholds suppressed a weak preference signal.

Each arm plays both seats at 320 new ten-stone starts descended from exposed development parents. The 320 distinct six-stone groups have no overlap with these teaching or proof origins. Average histories before taking a paired t interval across openings. Intervals are nominal and comparisons share starts. Neither half cleared the prespecified lower bound for any arm. All 49,920 games replayed. Six rebuilt graphs reproduced 59,425 primary decisions and commitments from an isolated directory without tapes, teacher or independently loaded model. No ARENA test, deployment or promotion. No change to Board 117 or the earlier championship and recording materials.

## A common way to learn addresses

The unchanged experimental Learn REPRESENT worker tried 169 address plans per task. It refits on fit plus review. Only the untouched test partition is held out from both. An independent interpreter scores exported predicates. The first two tasks share 480/160/160 six-stone origin groups.

* On selected proof leaves, the worker subtracted the candidate column and the number of stones in it. The selected 12 clauses recognised all 213 positive placements among 1,068 with zero false positives. Using all 23 caused six false positives. This is a conditioned sample, not a universal proof.
* For the autonomous teacher's favourite legal offers, the same worker retained no clauses for 191 positives in 1,104 offers. Strict conjunction discovery has limited coverage on these noisy objectives.
* On invented seven-token strings, select the occurrence after a marker. Six absolute clauses got all 160 held-out rows right, then none under a coordinate shift. In an exploratory follow-up we varied only the origin during fit and review. One acquired condition, a marker at relative offset −1, passed 160/160 on offsets 20–36 after training on 0–16. Renaming irrelevant values preserved all 160. Hiding the cue produced no activations. The shifted examples reuse the same strings.

The common induction engine can acquire relative addresses in these two bounded settings. Zero supplies the tactical joins. A single acquired programme transferring to natural language, arithmetic, or strategic scoring remains unproven. For Learn, test coordinate changes separately from replacing values, require all replies at a composition boundary, and keep proof provenance and withdrawal independent of the first emitted answer.
