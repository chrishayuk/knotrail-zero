# Foundation 2 · Can Zero recognise a fixable failure?

**Keep the incumbents.** The 30 learned predicates carried some information
about whether the frozen player could fail. They did not reliably identify
when changing its move would help. The cleanest positive finding was about
where the opportunity lay. Two policies that chose the same first move
could have very different prospects.

[Play the recorded G1 example](Agreement.html) · [Run the notebook](Qualification.ipynb) ·
[All panel results and intervals](TABLES.md) · [Original plan](PROTOCOL.md) ·
[Qualification addendum](RESUME.md) · [Priority control](PRIORITIES.md)

## What was tested

I reopened the 48 sealed exports without further teaching or fitting.
Each game had three primary and three replication histories. A was
Championship II Direct or VALUE fit 1. B was Championship I Direct or
VALUE fit 0. The 15 supplied observations included move number, action
count, previous move, coordinates and local counts around both proposals.
The researchers supplied the two policies, threshold language, parent
gates, reward functions, six paired continuations and qualification
criterion. Learn supported matched comparisons and the experimental
positive nomination mechanism. Zero supplied game rules and observations.
All new exact evidence was confined to assessment.

Each of two panels per game had 512 six-empty roots and 128 fresh
colour-paired competitive openings. The six histories shared each panel.
Intervals in the appendix average fits within root or opening before
estimating sampling error. They condition on these fits. Per-fit scores
and the two panels show instability separately. Comparisons are descriptive,
without adjustment for multiple tests. These are generated positions,
not a representative sample of human or tournament play.

## What failure means

A fixed policy fails if even one legal opposing sequence prevents its
win, including a draw. A **fixable** failure additionally requires that
some strategy could force victory. A **usable replacement** requires B
actually to force it. Only disagreement roots expose the alarm. The
separation using optimal minimax outcomes was a follow-up after inspecting
the registered policy results. It was never a training signal.

| Across the two panels, mean counts per fit | Connect Four | Othello |
|---|---:|---:|
| Disagreements / all positions | 365 / 1,024 | 417 / 1,024 |
| A failures among disagreements | 57 | 277 |
| Alarms | 18.00 | 309.33 |
| True failures flagged | 10.33 | 212.33 |
| Matched uniform expectation | 2.81 | 205.55 |
| Matched low confidence | 2.50 | 213.17 |
| Fixable failures | 0 | 107 |
| Fixable failures flagged / random expectation | 0 / 0 | 77.50 / 79.40 |
| B alone guarantees victory on disagreements | 0 | 34 |
| Such opportunities flagged / random expectation | 0 / 0 | 25.83 / 25.23 |
| A victories sacrificed by committing to B on alarm | 5.83 | 21.50 |

Alarm precision pooled over decisions was 57.4% and 68.6% respectively.
Recall was 18.1% and 76.7%. A simple matched confidence control ranked
roots by the historical frequency of sampled failure at the same legal
move count in that history's discovery block. Hash order broke ties. The
fixed 50% threshold flagged every Othello disagreement. Matched uniform
expectations use exactly K draws without replacement within each panel
and fit. The comparison is on root interventions, not a randomised
tournament. Neither decision accuracy nor a true alarm establishes the
alternative's value.

* Connect Four had just one fixable failure among **all** 1,024 positions.
  The two policies agreed there. Its incumbent had very little headroom
  on this particular examination. The result does not generalise to harder
  positions or the earlier solver benchmark.
* Othello had 251 fixable failures overall. In 135, the first move still
  allowed a forced win and the policy failed later. In 116 it immediately
  gave up the win. On disagreements, 53 immediately gave up the win and
  only 35 had a B move that restored a theoretical win with optimal follow-up.
  Among 107 fixable failures, alarms identified 36 versus 36.15 at random
  on panel 0, and 41.5 versus 43.25 on panel 1.
* At ply 54, Othello histories 0, 2 and 5 always fired and history 1 never
  fired. Its sole rule required ply at most 53. Only histories 3 and 4
  varied across those disagreements. Across both games, muting 7 of the
  30 accepted rules individually changed no root alarm on either panel.
  This says nothing about their discovery or earlier-game value. Full
  per-rule withdrawals and changed IDs are in the optimal/effects records.

## Search-free play and selective investigation

Repeatedly taking B's move on an alarm differs from committing to B for
an entire game. Per-move decisions added zero and lost 5.83 of 863 original
Connect Four guarantees on average. Othello added 45.17 and lost 37.17 of
337. The six Othello gain/loss pairs were 57/49, 0/0, 57/49, 45/36, 55/40,
57/49. Neither Othello panel established a positive lower bound. Ordinary
flat imitation and parent-enabled imitation both reproduced A. The
incremental and conjunction controls also failed the two-panel criterion.

| Othello, committed at the root | Mean simulated lines | New guarantees | Lost |
|---|---:|---:|---:|
| No intervention | 0 | 0 | 0 |
| Alarm then six pairs | 3,712 | 22.17 | 0 |
| Matched random then six pairs, expectation | 3,712 | 21.52 | 0 |
| Matched confidence then six pairs | 3,712 | 19.83 | 0 |
| Every disagreement | 5,004 | 29 | 0 |
| Every root | 12,288 | 46 | 0 |

These are counterfactual query costs from the same archived tapes. An
alarm leaves 69.8% of Othello roots search-free, but has no convincing
advantage over random at that query count. The paired surplus intervals for
safe gains include zero on both panels. Connect Four added no guarantees
under any of those probe gates. A particular policy winning against every
legal reply always earns the maximum six wins. Strictly beating that total
is impossible. Thus committing to A unless B strictly beats it protects
A's guaranteed wins. Re-selecting later or using a prediction as proof
invalidates that argument. A draw or loss only refutes that policy on
that root. It certifies nothing about B.

A separate supplied witness gate switches on the first tape where A
does not win and B wins. Checking A first and skipping B when A wins
reproduces the witness gate with 7,944 Othello lines instead of 12,288.
It also added 46 guarantees here. This retrospective replay saves 35.4%
of line count, without a CPU latency claim. Both gates can switch in cases
where neither policy guarantees victory. No competitive promotion follows.

### G1 · what a first-move gate misses

Of 46 Othello wins added by the strict probe gate, 17 were on boards
where the first actions were identical. On o0 root 36 both play G1.
White replies B1. A plays F8 and permits a 32–32 draw. B plays H6 and
wins 38–26 on the displayed line, with all eight terminal branches won.
The offline replay and notebook expose the exact lines. This illustrates
a limitation of disagreement-only routing. The gate cannot distinguish
these two futures at the root. No autonomous expansion of the threshold
language was demonstrated.

## Why imitation barely nominated anything

An independent reconstruction of the first screen found 2,472 Connect
Four and 3,436 Othello offers per method across six histories, including
directions that could not change the default decision. There were 1,178
and 1,664 nonempty switching conditions. A strict majority had to favour
B within a condition. All ties counted for A. Connect Four produced zero
positive conditions, even ignoring ties. Othello produced exactly one,
with 18 of 34 favouring B. Its private qualification improved three and
damaged ten, for a weighted net of −56. Ignoring ties would make 1,500
Othello conditions positive at screening. These overlap heavily and were
never installed or tested. This is a diagnosis of the supplied objective
and first-step screen. It does not rule out imitation as a learning method.

## Competitive decision

The alarm player switched to B on each positive prediction during a
game. Percentages average six frozen histories. Each entry contains
the primary and second assessment scores, with 256 games per panel per
player. Identical executable programmes share receipts. Native ARENA
Direct here is independent of the timed championship.

| Opponent | Incumbent A | Alarm player |
|---|---:|---:|
| Connect Four A | 50.00 / 50.00 | 44.04 / 44.11 |
| Native ARENA Direct | 37.30 / 38.67 | 33.76 / 30.01 |
| Othello A | 50.00 / 50.00 | 48.83 / 49.15 |
| Othello UCT 300 | 56.64 / 60.74 | 54.00 / 58.40 |

All six Connect Four fits scored below 50% against A on both panels.
The mean paired deficits against native ARENA were 3.55 and 8.66
percentage points. Both intervals exclude zero. The Othello paired
differences include zero against both opponents on both panels.
No new player passed the registered joint competitive and retention
requirements. No Guided or Champion change follows. No equal-time
comparison is implied.

## Inheritance, verification and next test

The registered secondary priority replay scored single thresholds on
the saved evidence from histories 3–5. Connect Four had no incremental
source offers to transfer. Its empty histories do not establish parity
between inheritance schemes. The three Othello source histories exposed
30 proposals and 45,917 recorded candidate examinations on those steps.
The indexed control also sorted 15,360 values per target. Bounded orders
scored 16 offers per target versus 287–292 for exhaustive. Every order
admitted a candidate in the same two of three Othello histories. Recent,
indexed, successful and independent orders produced identical aggregate
gains and losses here. The sample cannot establish faster lifetime
acquisition. There is no sustained lossless sequence in these results.

All 13 supervised assessment stages completed. They used about 589 CPU
seconds including monitoring, excluding panel preparation, earlier
training and subsequent audits. The pressure guard paused and resumed
the assessment. Interrupting a disposable process during its second write
preserved its first block, and a deliberately corrupted receipt exhausted
the retry limit. Reopening the completed supervisor reused all 13 stages.
The independent replay checked 48 exports, 288 blocks, 51,200 policy
verdicts on 2,048 unique roots and 24,576 terminal game records.
The notebook ran offline and the recorded replay passed Chrome keyboard
checks at 1440×900 and 375×770. See the [separate clock audit](results/qualification-clock.txt)
for a progress snapshot. The timed comparison remains open.

For Learn, record the policy identity, commitment horizon, candidate
visibility, alarm, verified failure, replacement benefit and cost
separately. For QLM, a low likelihood under the incumbent alone would
not justify an override. Measure the alternative's incremental predictive
value on the same evidence. The next Zero trial should predict *repair
by a specific alternative* directly, with examples of both unavoidable
failures and successful later divergence. Include equal-action cases,
test on fresh boards, and compare against simply running the cheap
witness gate. Keep optimal labels outside acquisition.
