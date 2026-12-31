# QUIET · Seven replies, one trap

**Zero transferred a conditional refutation to two unfamiliar boards.** The same graph tells the opponent how to win against every defence after a mistake. On one board the warning changes Zero's choice. On the other it confirms a move Zero already avoids. Competitive performance stayed at 50%.

[Play the proof offline](Quiet.html) · [Run the notebook](Quiet.ipynb) · [Reproduce](RUN.md) · [Initial plan](PLAN.md) · [Acquisition protocol](CONTROL.md) · [Replication freeze](REPEAT.md)

## The experiment to show on screen

On board **23,041** the frozen Direct student chooses 3. Remove application edge 10040069 and it still chooses 3. With the rule active it chooses 2, the only drawing move under perfect play. The recorded intervention went 2 → 3 → 2. This is a warning about 3. It does not guarantee Zero will hold the draw.

Play the mistake. Blue answers in 2 and creates no immediate winning threat. All seven defences are legal. Try 3, then reset and try 6.

| Amber defence | Only winning blue move under perfect play | Graph choice |
|---|---:|---:|
| 3 | 3 | 3 |
| 6 | 4 | 4 |

No single next column works for both. This statement concerns the particular quiet attack. Other ways to win may exist. The previous forcing grammar found no argument at this root. Independent replay covers one win in three plies, 36 in five and 30 in seven, measured from Blue's first move. The seven defences share three continuation nodes, even though the next move takes just two distinct values.

Build 0 acquired this rule on a ten-stone position. It transferred to the twelve-stone board above and, reflected, to a different ten-stone board **60,646**. Here defences 2 and 5 require answers 4 and 5. The same rule vetoes 5 while the incumbent already prefers 6. The two board identities differ even after reflection. The third case requiring conditional play, **45,417**, had no available repair. Every initial action loses. These examples were identified after assessment.

## QUIET-001 · Measure the opportunity first

Before acquisition we fixed the player and searched the earlier 8,192 exposed positions. For each mistake count a constructive win if a winning strategy exists within the horizon, or an avoidable loss if the opponent can force defeat after the incumbent action and a better move exists. The negative test grants hindsight in choosing a replacement. A ply is one move, counted from the first attacker move, after the vetoed action for negative proofs.

| Plies | Missed wins | Avoidable losses | Both | Unique |
|---:|---:|---:|---:|---:|
| 5 | 9 | 21 | 1 | 29 |
| 7 | 16 | 38 | 3 | 51 |
| 9 | 22 | 45 | 4 | 63 |
| 11 | 29 | 51 | 4 | **76** |

The expanded language covers all 25 earlier opportunities plus 51 more. That is 76 of 731 errors and 0.93% of the panel. Another 513 refutations at eleven plies occur on already lost boards. These ceilings concern these two forms of proof only.

## QUIET-002 to 006 · How the learner works

The six training histories reuse 18,432 autonomous observations, 15,693 distinct boards up to reflection. The shared student is frozen. Zero mines finite winning strategies on both sides. For negative evidence it requires a teaching disagreement. For each sign it keeps up to 128 arguments per build, preferring disagreements, shorter proofs and different six-move origins. The retained banks contain 768 constructive and 499 negative arguments. Of these, 289 and 394 respectively contain at least one quiet action.

Humans supplied the game, legal-action mask, bounded existential and universal search, priorities, compiler, reflection, response grouping and execution rules. The teacher found actions and proof branches. The compiler specialises the proofs to ranges of current column contents. It requires room for moves, coverage of every possible reply, witnesses for terminal lines and protection against intervening losses. It conservatively chooses one witness for each constraint. Identical suffixes share nodes. Equal scores alone never merge responses. This demonstrates reuse of compiled arguments within a supplied language. It does not demonstrate autonomous invention of the language or new combinations of previously separate proofs.

Core 0.10.2 stores current-column predicates, application grants, choices, grouped reply masks and continuation links. Experimental Learn 0.2.0-alpha.1 records evidence and private permission with incomplete ancestry and promotion disabled. Zero owns the proof machinery. Coordination with Learn established the reply checks and scope limits. No generic Learn proof worker was available.

At load time [play.py](play.py) indexes ranges by current column value. At a fresh decision it intersects seven bitsets in each orientation. An immediate win has priority. Otherwise a constructive grant commits the player to a strategy. A veto removes an option and falls back to the frozen ranking if possible. On a committed turn the player reads one edge indexed by the real opponent move. No inference search, generated successors, simulated replies, recursion or board-to-answer table. Negative certificates are inspected from the attacker's side only during verification and demonstration.

The independent checker verifies all 1,267 certificates across their permitted column domains. It checks 203,301 reply occurrences, 69,847 grouped occurrences and 170,740 terminal leaves. There are 8,694 stored action nodes across the six graphs. Removing any one of seven replies or three groups from the example fails the certificate check. Eleven private grant withdrawals changed decisions and historical replay restored all eleven. Other grants and suffixes were unchanged.

## QUIET-007 · Transfer and the missing opportunities

Fresh action panels contain 8–19 stones with multiple admissible moves. Exact identities and mirrors were excluded against known training inputs, protected failures, prior tests and between action panels. The samples can share earlier ancestors. The 23 shared failures remained quarantined. All six builds still choose the losing column 4 on position 401. No solver, neural opponent or book supplied training evidence. Grading used an independent perfect-play solver after the decisions froze. Only matched positions needed grades on replication.

| Across six builds | First 8,192 | Further 65,536 |
|---|---:|---:|
| Distinct roots matching any rule | 135 | 1,119 |
| Build and root matches, including overlaps | 203 | 1,706 |
| Multiple matching arguments | 43 | 245 |
| Commitments / incumbent rejections | 192 / 4 | 1,579 / 34 |
| Quiet argument matches / distinct roots | 4 / 4 | 34 / 33 |
| Quiet commitments / rejections | 2 / 2 | 9 / 7 |
| Combined changed / improved / worse | 39 / 1 / 0 | 343 / 4 / 0 |
| Quiet only changed / improved / worse | 3 / 1 / 0 | 10 / 2 / 0 |
| Forcing only changed / improved / worse | 36 / 0 / 0 | 333 / 2 / 0 |

Counts of changes are build-position pairs. Committing and re-evaluating give identical first decisions. A quiet argument can contain a quiet move later in the proof. On 34 activations the opening attack itself was quiet. All 1,879 terminal paths passed actual reply dispatch. Five needed distinct next actions within the remaining proof budget. A subsequent perfect-play check of all 238 reply positions confirmed three still needed branching without the horizon limit.

The fresh panel had 744 errors and **80** available repairs. A post hoc guard bypass applied every stored plan in both orientations with the original move bindings, allowing earlier wins and skipping unavailable replies. Only **seven** roots had a valid relevant proof, all negative. The static guards recognised one, board **3,787**. The other 73 need different arguments or bindings within this test. Relaxing the guards alone has little scope. The bypass uses hindsight and game-tree verification and is ineligible for play.

On boards 3,787 and 19,071 the veto led to the only winning move. Neither revised policy proved a win within eleven plies. On **19,071** Zero plays 3, the opponent answers 4 and Zero plays 4. Only 6 keeps the win. Judging the first move would miss this failure.

## QUIET-008 · Whole games

Two panels of 160 new ten-stone starts, both seats, six builds, four arms. Openings have distinct six-stone origins within this examination and continue previously exposed eight-stone parents. They do not constitute untouched championship evidence. The remaining 607 groups stayed reserved.

All four arms scored **50.00% in each panel** against the frozen Direct student. Each arm had 1,812 wins, 216 draws and 1,812 losses. All paired averages were 50%, giving no empirical variation for the planned interval. This does not establish equivalence on other openings. Combined play changed 14 of 31,240 decisions, with 58 turns carrying commitments. Quiet-only play changed one. The independent grid referee found zero errors in 15,360 games. No external match, competitive promotion or video change.

Freshly rebuilt graphs reproduced all six pins. Isolated runtime replay matched all 31,240 primary decisions and their commitment tokens. Graph files including the incumbent occupied 10.2–11.3 MB each. Median incremental decision cost was 2.25–2.28 microseconds across builds on this machine, using three timed passes after warm-up with cached base decisions. This excludes loading, base evaluation and IPC. No end-to-end speedup claim.

**Next experiment.** Learn arguments with roles for the landing square, support and winning line, then bind those roles to the current board under independently checked conditions. First measure how much past the seven fixed-plan opportunities those bindings could reach. Keep the execution check and grade complete continuations separately.
