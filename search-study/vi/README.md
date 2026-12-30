# Zero VI · What can a learner forget without changing its next move?

**Othello · local research · 30 December 2026**
[Try a single acquired address](pair.html) · [Replay two futures](branch.html) · [Run the notebooks](reproduce.md) · [Study design](protocol.md) · [Fresh replication](confirmation.md)

**A small record of which computations had worked before changed what a new player learned.** Removing that record left the starting scorer unchanged. After two offline learning cycles, players that could consult the record scored **51.32%** against UCT 100. Their paired controls scored **41.54%**. The advantage appeared in both new teaching cohorts. It narrowed to 2.42 percentage points after ten cycles. Repeating this process across ten tasks produced a plateau, and charging for the original learning removed the single-task cost advantage.

The conclusion is specific to **early competitive learning within Othello**. We did not establish a better ultimate player, a reliable reduction in teaching examples, or an ability to keep accelerating across tasks. VALUE remains the competitive reference. These are experiments with inherited Zero IV scorers and Zero V knowledge. There is no production player change.

## How to inspect the finding

Open either HTML file locally. Use the buttons, arrow keys and reset. These are self-contained replays of selected evidence. The notebooks independently compute the decisions.

* [One-edge.ipynb](One-edge.ipynb) follows the most frequent old pair, coordinates (3,16). Its two identifiers can be encoded in two bytes. They say which feature to **try**, with no sign or weight. On fresh history 0, root 404, after one update, two independently fitted weights add 0.187366 to the H1 score. With the address, Black forces a win by at least 22 discs. Cutting it before learning leads to A8 and a possible loss by two. Muting the fitted contributions afterwards also loses. The exact examiner only checks consequences.
* [Earlier-learning.ipynb](Earlier-learning.ipynb) reconstructs the replicated competitive contrast. [branch.html](branch.html) includes a gain, a loss and later catch-up. Individual boards illustrate mechanisms. All estimates include the unfavourable cases.
* [Eight-boards.ipynb](Eight-boards.ipynb) checks an exact representational limit and lets the reader bypass individual dependencies. This is a **different arm**. The competitive advantage above required no extra expressibility.

## What was learned

Each source fits a policy to 48 independent-stream UCT 128 games, using 36 for discovery and 12 for private tests. It offers all 1,056 spatial features on each of six rounds. The new task rotates to a different inherited scorer and a different teaching stream and search budget. No score from the final examination can be used to propose, reject or select a revision.

The target gets **32 games for fitting, 16 for private qualification**, and a further 16 are held out from learning. We remove single-action rows and duplicate positions up to rotations and reflections. The ordering and exceptions are in the linked protocols. The 36 fresh panels retained a mean of 1,608 teaching and 803 private decisions per target. Ensembles, labels from exact play, Edax and neural opponents are absent. Scoring a move uses no inference search.

Each learning block considers 64 candidate columns unless specified, rescanning them for eight coordinate updates. The graph privately tests three step sizes. It publishes the lowest strictly improved private visit cross-entropy or holds, keeps all three trial pins, advances the menu and reopens in a new process. A hold is an attempted cycle. Improved private loss is a proxy and can harm play.

| Arm | What the new learner receives | Result after 10 cycles in the first 12 histories |
|---|---|---:|
| A | Original vocabulary, uniform random menu | 52.64% |
| B | Old coefficients applied to the new base, A's menu | 53.09% |
| C | B plus up to 32 previously accepted addresses given priority | 52.56% |
| D | B plus accepted and rejected proposal addresses and 16 opportunities per block to condition on earlier activations | 52.23% |
| P | C's priority mechanism, no old weights, A's starting behaviour | 52.80% |
| S | Equally expressive scratch relative to A and P, exhaustive 1,056-column menu | 53.86% |
| Random | Fixed random list of matched length plus random fill | 51.99% |
| Optimise | Adjust contributions at old accepted addresses only | 51.38% |
| Ungated | Same ordinary address order as D, conditions removed | 53.13% |

Each percentage is a score against UCT 100 on the same 128 paired starts in this first study. The initial 55,296 game paths include other stages and interventions. B, C and D bring existing solutions, so retention is measured against their **own** starting policies. D receives a projection of the source history. It does not retrieve the original source labels.

## What replicated

**The first primary endpoint failed.** After two cycles, the difference P minus A in held-out visit share of the selected move was +0.153 points [−0.063, +0.370] and +0.133 [−0.236, +0.503] across the two six-history cohorts. Four teaching games gave +0.174 and +0.102 points, twelve gave +0.023 and +0.262. All four intervals include zero. P reached the two-block exhaustive player's visit-share target by cycle ten in 8/12 histories, A in 9/12. Never-reaching runs are censored. We cannot claim that fewer teaching observations suffice.

In contrast, the first study's **secondary** two-cycle UCT advantage was +7.16 and +4.56 points. We registered a new primary comparison before generating fresh histories. This distinction matters. The following estimates exclude all 12 initial histories.

| Fresh UCT 100 comparison, two blocks | Independent learner and start panels | P minus A in percentage points | Positive panels |
|---|---:|---:|---:|
| UCT 1,024 teaching | 18 | +8.97 [4.97, 12.98] | 14 |
| UCT 512 teaching | 18 | +10.59 [8.06, 13.12] | 18 |
| Pooled, descriptive | 36 | **+9.78 [7.52, 12.04]** | **32** |

Both cohorts passed the prespecified positive lower-bound criterion. Each history had 128 distinct new 16- or 24-placement random starts, colours reversed, identical opponent RNG streams for the comparison. Draws count half. There were 9,216 games per arm. Two-sided paired 95% Student intervals use the independent history and opening panel as the unit, conditional on three inherited scorer pairings. These are different teaching and playing populations, with global duplicate exclusion. They are not 9,216 independent training replications. Conditional paired-start sampling alone gave a narrower pooled half-width of 1.20 points. Pooled effects by inherited pairing were +9.88, +12.86 and +6.61 points.

### What else could explain it?

* Equal acceptance counts. P and A both averaged 1.86 accepted blocks out of two. Removing the acquisition link reproduced A's proposal and score trajectories. Restoring it reproduced P's. Their initial score vectors matched. These graph revisions can have different identifiers because their histories differ.
* Old coefficients alone scored 44.87%. Adding their feature priorities yielded 48.90%, a paired gain of 4.03 points [1.90, 6.16]. The unweighted P arm was stronger here.
* Random fixed priorities scored 41.80%, single features first 44.04%, and screening the first two new games 42.48%. Priorities learned with scrambled old visit assignments scored 47.85%. P exceeded that control by 3.48 points [1.59, 5.36], although effective list lengths differed. Some useful ordering can survive label scrambling.
* A later [target-only screening check](screen.md) on the same panels used every feature on a sixteenth of new teaching rows, then fitted 64. It scored 44.66%, 6.67 points below P [4.63, 8.71] at 0.243 CPU seconds per fit. This is a retrospective robustness test.
* Exhaustive scratch scored 52.37%. P minus S was −1.05 points [−2.99, 0.89]. No equivalence claim. At ten cycles P and A reached 52.65% and 50.23%. The gap was +3.93 [1.99, 5.87] and +0.91 [−0.99, 2.81] by cohort. The early advantage shrank.
* The three most frequent source addresses from the original twelve histories gave +5.37 points over A, the first alone +4.13 [2.72, 5.54]. That single feature was fitted in 34/36 new histories. Muting its learned score contribution cost 6.03 [4.99, 7.08] points. The muted fit scored 1.90 points below never prioritising it. Other weights had adapted. The two-byte description excludes the cost of discovering the pair, storing the graph and fitting the weights.

All comparisons beyond the two registered cohort contrasts are descriptive. No adjustment for searching across secondary outcomes. See [compact probes](subset.md), [two interventions](mechanism.md) and [comparison data](results/confirm/comparisons.json.gz).

## Can the learner keep earlier capabilities?

A capability here is a **specific** root on which the fixed player wins against every legal reply. This requires preserving the continuation, including passes. Merely making a move with the best attainable win/draw/loss value is a weaker test. The 1,024 independent six-empty roots alternate uniform and edge-biased histories. They are common to all new fits, so cross-history intervals condition on that root set. Every legal first move was checked by a separate Python minimax implementation. Exhaustive evaluation is isolated from the learner.

| Fresh mean | Optimal first move | Complete wins | Still holds from entry | Missing from entry |
|---|---:|---:|---:|---:|
| Shared starting scorer | 88.54% | 369.67 | 369.67 | 0 |
| A after two | 89.01% | 377.44 | 339.58 | 30.08 |
| P after two | 89.05% | 384.83 | 341.33 | 28.33 |
| A after ten | 89.12% | 382.83 | 337.50 | 32.17 |
| P after ten | 89.08% | 385.83 | 338.56 | 31.11 |

At two cycles P gained 7.39 complete wins [4.06, 10.72] relative to A despite a first-move accuracy difference of just 0.033 points. At ten, P retained 91.58% [91.11, 92.04] of its original guarantees. Over the ten revisions it first acquired 58.61, lost 65.89 and recovered 23.44 wins per fit, counting repeated transitions. Of the first acquisitions 47.28 were still held at the end. Net gain was 16.17 [12.72, 19.62]. Only two of 360 attempted cycles gained a win without losing one. The longest streak of net gains was six. No P history finished at 95% retention.

![Changes in held and missing guarantees over ten offline cycles](retention.svg)

A second [qualification test](consequences.md) reran the first 12 D histories from stored examples. Each candidate played deterministic continuations on 128 stored positions in both seats against its frozen initial base. Every method paid for the same private games. The original imitation gate reproduced its trajectory exactly. These are paired alternatives on one set of histories.

| Gate | Accepted out of ten | Initial wins retained | Net complete wins | UCT 100 |
|---|---:|---:|---:|---:|
| I · imitation | 7.83 | 93.13% | +16.75 | 52.46% |
| W · best improving continuations | 4.00 | 94.48% | +14.17 | 51.48% |
| H · combined with 95% preservation | 0 | 100% | 0 | 40.69% |

W's 1.35-point retention advantage [0.92, 1.78] shrank to about 0.15 points when compared at the same accepted count. The strict H gate rejected every block. It failed as a learner. Neither alternative demonstrated a competitive improvement.

## Does knowledge make learning progressively easier?

[Six lineages](prefix.md) each received ten distinct tasks, using stored training histories only. At each prefix an independent fork faced **the same downstream task** with the same teaching sample, initial scorer, random seed and two-block budget. The driver promoted the 32 most frequently acquired addresses, counting each once per lesson. Each fork was isolated from the chain. New assessment starts were used after freezing.

| Earlier lessons | 0 | 1 | 2 | 3 | 4 | 5 | 6–10 |
|---|---:|---:|---:|---:|---:|---:|---:|
| UCT 100 | 45.90% | 46.91% | 50.78% | 49.19% | 50.00% | 49.48% | 49.67% |

All six lineages produced exactly the same downstream development score digests from lesson six through ten **within each lineage**. Ten minus one was +2.77 points [−3.80, 9.34]. Aggregating the ordinary fits without feedback scored 50.62%. Exhaustive downstream search scored 50.72%. Reuse helped early in a different, larger comparison. This test offers no evidence of sustained acceleration. The bounded frequency directory may favour what it has already made easy to find. That explanation remains a hypothesis.

## Are new representations themselves transferable?

D lets a learned test condition the execution of a later one. In an [adaptive search for exact counterexamples](witness.md), ten of twelve D fits had at least one eight-board example with a nonzero signed difference in learned move margin that no linear reweighting of the starting features could reproduce. Six had a contribution from depth three or greater. Histories 2 and 7 yielded no witness within the search. These are existence proofs in a supplied language. They do not measure population frequency.

In history 6 the accepted dependency chain was **1064 → 1340 → 1372 → 1380**. On eight legal boards the signed contrast with signs + − − + − + + − is zero separately on all 1,056 fixed features and all 112 earlier terms. Linearity makes zero unavoidable under any choice of their coefficients. Only node 1380 has nonzero activation contrast (−2) in the last block. Its fitted coefficient −0.007668 yields **+0.015336** in the A5 minus D2 adjustment. The full IV scorer stays fixed. The eight boards, exact integer margins and original choice triples are in the third notebook.

Bypassing the final gate erases the contrast. Individually bypassing either earlier gate preserves it. Muting just this term changed two first choices on the separate initial endgame panel without losing a guaranteed win. Executing it unconditionally lost four wins and gained one. Those edits answer different questions. This proof neither establishes a minimum necessary depth nor rules out matching the chosen move through a different score function.

The [direct condition transfer test](bridge.md) kept **every** source D activation with all inherited weights set to zero. Twelve downstream problems used different inherited scorers and retained UCT 768 evidence. Every arm started with the same scores. New fitted terms reused a mean 3.83 gates. On fresh panels, original conditions scored 48.86%, the same addresses without conditions 48.42%, randomly reassigned conditions 46.83%, A 45.78% and S 51.20%. Reuse minus flat was **+0.44 points [−3.63, 4.50]**. The respective mean complete wins were 331.17 and 329.08 on 1,024 new roots. The interpreter matched 770,907 compiled scores. This probe reused old teaching streams across studies and included all D fits, even those without certificates. D itself had also failed to beat its ungated control convincingly. The representation and acceleration findings cannot be joined into a single claim of recursive abstraction.

**Did those very same discoveries transfer?** A retrospective [identity check](lineage.py) de-duplicates the 16 nested certificates to 14 (source history, node) pairs. All 14 appeared on the transfer menus. After two blocks **none** had a new nonzero coefficient for the same pair and gate index, or directly gated a new nonzero term. Other conditions did get used. This tests direct identity only. Equivalent computations under different identifiers, indirect dependencies and reuse with more time remain possible. The examiner selected the examples retrospectively, so 0/14 is not a general transfer rate.

## Work, storage and lifetime costs

Native CPU seconds include preparation of each learning payload, graph initialisation, process reopening, proposal fitting and private qualification. Timing varies with machine load. They exclude compilation, reporting, external matches, exact examinations and the cost of the inherited IV/V platform common to the comparison. The worker cap was two, each at low priority with one CPU thread and no GPU. These are local measurements.

| Mean per fresh task | CPU seconds | Work or storage |
|---|---:|---|
| Donor UCT and fitting | 2.218 | 371,684 simulations and 6,336 offered columns |
| Common target UCT generation | 7.346 | 1,488,725 discovery, 745,799 private and 744,021 held-out simulations |
| A through two cycles | 0.1711 | 128 column offers, 1,024 coordinate scans |
| P through two cycles | 0.1714 | Same, 74.7 bytes of raw pair IDs before deduplication on average |
| S through two cycles | 0.4025 | 2,112 offers, 16,896 scans |
| P including one donor | 2.3894 | Excludes common target UCT |
| P through ten cycles | 0.8233 | 7.97 MB repository, 2.93 MB compressed |

P's two-step database averaged 1.99 MB. Its average maximum step RSS over those two steps was 18.6 MB. The recorded maximum native job RSS over the initial and fresh fitting panels was about 75 MB. That is not a whole-system peak. Simulation totals include generation before deduplication. The cost for 64 new games includes the separate 16-game exam, so it overstates teaching-only CPU. Despite examining 16.5 times fewer columns than S, P spent about 43% of the downstream fitting CPU of S. Reusing one donor ten times would cover its original cost at these mean rates **if performance held**.

It did not reliably hold in the [fixed-library test](payback.md). We charged one preselected donor across 48 new UCT 384 or 768 histories. F scored 44.54%, A 43.05%, target-only coarse screening 45.75%, and S 51.53%. F minus A was +1.48 [−0.23, 3.19], F minus S −6.99 [−8.92, −5.07]. It failed the prespecified three-point margin. A matched 14-address scrambled alternative beat the corresponding real list by 2.31 points. The fixed list lacked (3,16), but the donor and population both changed. We cannot attribute the failure to one pair. Aggregate CPU was 226.38 seconds for F including its source versus 223.91 A, 224.06 screening and 236.54 S. The 215.20 seconds of common target generation dominate. Lower cost at matched strength remains unproven.

## What Knotrail did

Native graph nodes store the evidence, inherited rules, scoring dependencies, proposed consumers, discovery index, proposal and qualification operations, and revisions. Node 509 is the current result, 510 the proposal, 511 qualification, 520 the address index, 522 its priority list. The list feeds discovery. It has no path to the current move score. A change there can alter future behaviour without changing current execution. Distinct graph histories need not have equal revision identifiers.

Researchers supplied the board engine, earlier frozen models, encoding, comparison and counting operators, iteration, conditional execution, objective, optimiser, menus, step sizes, gates, curriculum and alternate experimental arms. Rust implements the operators. Python orchestrates the studies and extracts ordered IDs and frequency lists between tasks. The fitted addresses, coefficients and conditional dependencies are acquired. Edits happen on private branches of a native repository. Each ordinary continuation process receives its binary and state only. Solver data never enters the fit. The preserved source and target traces permit reconstruction. A permanent research archive still needs its versioned operator implementation to execute.

The primary compiled player agreed with native graph execution on all 3,261,955 candidate scores in 355,680 nonforced decisions. There were also 19,189 forced turns including 4,362 passes. We verified complete replay, removal and restoration across all 36 fresh fits. The archived [trajectories](results/confirm/trajectory.csv) retain identity-level transitions through the accompanying per-history proof files. See [reproduction](reproduce.md) and [the next falsifiable test](next.md).

[Audit boundaries and baseline checks](audit.md) · [Study checksums](SHA256SUMS)
