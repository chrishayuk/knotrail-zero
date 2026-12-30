# CONTINUITY · What survives an opponent's reply?

[Protocol](protocol.md) · [Replay instructions](reproduce.md) · [Earlier USE results](../use/README.md)

**The strongest gain came from reading the current board more effectively.**
A new board-only adjustment scored 86.13% against UCT 30 and 70.49%
against UCT 100. Gated memory scored 85.55% and 70.49%. It changed many
moves and occasionally preserved a win. We found no clear match advantage
from carrying history. In the original demonstration we can repair the
entire continuation by suppressing two competing contributions locally
in an offline diagnostic.

## 001 · How often did Zero abandon a win?

We solved every position with at most eight empty cells on the frozen USE
selected player's two UCT 30 panels. Values assume perfect play by both
sides. A continuation opportunity starts when Zero makes a winning move,
the opponent replies and Zero has another turn. We count abandonment if
that next action concedes a draw or a loss. A player can preserve a
theoretical win without possessing a strategy it can actually execute.

| Archived sample | Opportunities | Abandoned | Rate |
|---|---:|---:|---:|
| First panel | 2,062 | 60 | 2.91% |
| Replication | 3,082 | 93 | 3.02% |
| Combined | 5,144 | 153 | 2.97% [2.47, 3.48] |
| Both own turns have alternatives | 4,088 | 151 | 3.69% [3.07, 4.32] |

Of 1,920 games, 1,608 offered at least one opportunity and 153 showed
an abandonment. The move surrendered 96 wins to losses and 57 to draws.
The opponent had a single placement in 36 cases and had to pass in 10.
The restriction to late positions matters. The experiment cannot estimate
the rate of abandoned plans over whole games.
[Counts](results/incidence.csv) · [Individual errors](results/errors.csv)

## 002 · Knowledge, access and the failure in 6077

In 140 of the 153 failures a winning destination on the second turn
was already legal on the first. Among still-legal alternatives, a
previous leader after excluding the played move would have won in only
38 cases. One of the three frozen policies had a winning current leader
in 89. These are overlapping retrospective opportunities. Recognising
the right leader without access to the answer is a separate task.

### Game 6077

The archived player is history 1, with indices starting at zero.
With four empties it prefers A7 to B7. A prediction about B4 had made
that choice possible. B8 was legal and ranked last. After the only
reply B7, all three historical policies prefer the losing A8.

| Signal on the second decision | A8 | B8 |
|---|---:|---:|
| Original base score | 0.36519 | 0.00000 |
| USE score | 0.44039 | 0.08847 |
| New board-only score | 0.04958 | −0.04330 |
| Gated history after A7 | 0.05320 | −0.05787 |
| Exact value with perfect continuation | Loss | Win |

The memory gate opens. Its effect increases the wrong margin. The new
board-only player starting at the root chooses B8 immediately, also
theoretically winning. The line B8, B7, A8, A7 still defeats it. All
21 player/history pairs tested from this root admit a defeat.
[Scores](results/6077.csv) · [Worst legal continuations](results/lines.csv)

**The original player has evidence for the correct move.** Of the
terms that distinguish the moves, 13 favour B8 and 10 favour A8.
Their total opposing contributions are 0.49131 versus 0.84323. Two
base terms, indices 22 and 23, add 0.34141 and 0.17530 to A8. Each
tests offsets around a candidate, including observations outside the
board. Neither helps B8 here. These are ordinary learned terms from
the [frozen policy](../iv/results/671105/4-1.policy).

| Suppressed terms | First move | After B7 | Worst final disc margin |
|---|---|---|---:|
| None | A7 | A8 | −2 |
| 22 only | A7 | A8 | −2 |
| 23 only | A7 | A8 | −2 |
| Both | A7 | **B8** | **+14** |

The pair is a minimal intervention by number of terms on that decision.
We suppressed it at every own move from the root, checked every legal
opponent continuation and included every own tie. This demonstrates
that adequate behaviour is accessible without extra history in this
case. The same suppression displaced the played move on 78 of 2,219
other archived late decisions, improving three game values and worsening
four. Those are single-turn counterfactuals, not replayed full games.
The pair was selected retrospectively. No masked player entered a
tournament or supplied training evidence.

[Term contributions](results/attribution.csv) · [Interventions](results/occlusion.csv)
· [Training overlap check](results/isolation.csv)

## 003–006 · What the learner retained

All training uses new CPU rollout self-play. Each history has 128 games
at UCT 512. The first 80 fit adjustments to visit distributions, the
next 16 fit trust on held-out trajectories, and the final 32 measure
prediction. No tactical feature, solver value or game 6077 prefix is
supplied. The primary models were frozen in 12f15f8 before competition.

* **Board** uses six current scores per legal action. They are the
  frozen parent's total, its base, the contributions of all marks and
  of repeated marks measured by removal, and the totals from the
  other two frozen histories. It learns interactions, relative leaders
  and changes with board fill. This is a stronger ensemble with extra
  training. Its advantage over the parent cannot be assigned to any
  one change. The three fits share sources.
* **Carry** adds the previous own turn's six values, leader flags and
  availability per action, plus interactions with the previous chosen
  action's evidence. **Slow** adds an accumulated trace discounted by
  0.7 per own decision. An own pass resets these memories. The two
  traces and chosen scores occupy 13,568 bytes of float64 payload
  per player, excluding Python and model overhead.
* **Gated** predicts whether the accumulated version reduces visit
  cross-entropy relative to board-only. Its linear regression uses
  overlap of legal sets, surviving leaders, score change, disagreement
  and board fill. If it rejects history it uses the board-only score.
  **Release** additionally drops previous traces on rejection before
  recording the new decision. Clearing all traces exactly restores
  board-only scores. The gate selects whether to read the trace. No
  abstract objective is explicitly represented.
* **Forecast** was added after the primary panel. It predicts next-turn
  visit share for each unplayed legal action using only evidence at
  the current decision and the move just selected. A vanished option
  has zero target. A surviving forecast can outlast a weaker refresh
  with the same discount. A fitted signed correction decides how much
  it affects the current score. Removing this contribution exactly
  restores the board-only player. This experiment tests predicted future
  actions as a proxy for an intention.

The gated model slightly improved visit prediction in all three fits.
It changed 1,620 of 16,500 actual choices relative to the board-only
alternative on its primary trajectories. The forecast changed 1,745
of 12,398 on the secondary panel. Only 122 chosen options carried a
forecast older than the previous own turn. We supplied the retention
machinery, discount, candidate operators and reset choices. Their useful
organisation remains open.
[Validation 0](results/fit-0.csv) · [Validation 1](results/fit-1.csv)
· [Validation 2](results/fit-2.csv) · [Forecast](results/plans.csv)

## 007 · Search-free qualification

6,912 games from 224 fresh random legal 16-placement openings. Both
colours, identical opening panels and shared turn seeds within each
comparison. The first panel has 128 starts, six arms, three histories
and 768 games per arm. The follow-up has 96 separate starts, four arms
and 576 games per arm. Draws count half.

| Player | UCT 30 | UCT 100 |
|---|---:|---:|
| Frozen USE parent | 75.85% | 60.94% |
| Stronger board-only | **86.13%** | **70.49%** |
| Previous turn | 83.59% | — |
| Accumulated | 83.98% | — |
| Gated | 85.55% | **70.49%** |
| Release on rejection | 84.38% | — |
| Forecast | — | 68.14% |

The primary gated minus board-only comparison was **−0.59 percentage
points** [−3.33, +2.16]. At UCT 100 the estimate was 0.00 [−4.18,
+4.18]. For forecast it was −2.34 [−7.25, +2.56]. Board-only improved
over its frozen parent by 10.29 [6.68, 13.89] and 9.55 [4.78, 14.32].
Each history contributed a positive board-only gain in both panels.

These are approximate paired 95% normal intervals over opening means,
averaging colours and fits, conditional on the three players. Ratio
intervals use a first-order approximation clustered by opening. Other
than the primary comparison, results are exploratory and unadjusted for
multiple comparisons. More compute and storage are used by the new
scorers. The controls match evidence and opponent settings. They do
not establish superiority at equal CPU time. The harness evaluates
alternative scores for instrumentation even on control paths.

[UCT 30](results/play.csv) · [UCT 100](results/strong.csv)

### Do the players reach different opportunities?

| Panel | Board-only losses of a win | Gated losses of a win | Difference in rate, pp |
|---|---:|---:|---:|
| UCT 30 | 38/2,242 | 28/2,201 | −0.42 [−1.11, +0.27] |
| UCT 100 | 51/1,447 | 34/1,405 | −1.10 [−2.22, +0.01] |

These denominators depend on earlier choices. We replayed the **same
prefix** through both readers before each eligible decision, recording
actual historical actions into the context. This intervenes on one
move. It cannot assign the full-game difference to a single mechanism.

| Source of the positions | Board-only errors | Gated errors | Fixed / hurt |
|---|---:|---:|---:|
| Archived USE, 5,144 opportunities | 155 | 156 | 14 / 15 |
| UCT 30, board-only paths | 38 | 42 | 6 / 10 |
| UCT 30, gated paths | 30 | 28 | 5 / 3 |
| UCT 100, board-only paths | 51 | 45 | 7 / 1 |
| UCT 100, gated paths | 40 | 34 | 7 / 1 |

The two UCT 100 comparisons share openings and can share turns. Do
not count them as two independent replications. The gated readout
eliminated six net errors on either set. The raw difference of 17
also reflects different trajectories. UCT 30 shows no consistent
direction. On the archived sample the board-only player corrected 38
original mistakes and introduced 40. This is a concrete case where
match strength improved without reducing the same-board error count.

[Rates](results/rates.csv) · [Fresh comparisons](results/routes.csv)
· [Archived comparisons](results/matched_totals.csv)

### Can the player actually finish?

The 64 fresh random four-empty boards contained 31 winnable roots,
hence 93 winnable root/history pairs. With no previous context, we
tested every opponent reply and every tie in the chosen policy.
Board-only converted 73 pairs and the parent 71. Carry and slow each
converted 75. Gated, release and forecast each converted 74. Each
memory method retained all 73 board-only guarantees on this small
sample. For gated versus board-only the difference was +0.52 pp
[−0.50, +1.54] measured over all 64 roots and three histories.
This is weak evidence given the very few changed outcomes.

[All paths by root](results/forced.csv) · [Summary](results/conversion.csv)
· [Forecast margins](results/plan_conversion.csv)

## 008 · Limited transfer check

The same learning and gate code was refit from scratch with six
current action signals from frozen Connect Four models. Three streams
each supplied 128 training and validation games and 64 additional
test games. The adapter used column identity across turns, the
Championship II Direct score with a finite floor, Championship I
direct, guided and champion policy scores, eligibility under the
frozen filter and the difference from the earlier filter. Targets came
from separate 512-simulation rollout self-play. No Othello weights
or observations crossed over.

Across 192 held-out games, agreement with a leading visit action
averaged 52.33% for board-only and 52.87% for gated, a difference
of +0.54 pp [−0.02, +1.10]. All three point estimates were positive.
We averaged positions within game and used game as the uncertainty
unit. This tests predictive transfer of the fitting procedure. No
Connect Four tournament or inference-time search was performed.

[Per-game transfer](results/transfer.csv) · [Summary](results/transfer_summary.csv)

## Recommendation

Keep the board-only model as a local research control. It has the
clearest competitive result. Replicate the UCT 100 continuity signal
with independent fits and enough new openings to resolve a one-point
change in abandonment rate. Record the exact positions shared between
the two trajectories.

For acquisition, test whether a computation can learn when a familiar
positive contribution is misleading. In 6077 the winning B8 already
receives favourable evidence. Two larger terms drown it out. Learn
conditional changes from self-play consequences, compare against equally
costly board-only growth and measure both rescues and collateral losses.
Keep the specific indices, the position and the exact solver confined
to evaluation.
