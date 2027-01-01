# Foundation 2 • Retaining a strategy

[Protocol](PLAN.md) · [All measurements](TABLES.md) · [Board 194 notebook](Board194.ipynb) · [Replay data](results/)

**Keep Foundation 1.** Retaining a policy changed strategically important
decisions in both directions. It rarely changed what Guided actually played.
The independently confirmed Direct preservation argument in [Repair](../repair/README.md)
still requires faithful execution of a frozen policy. Neither a search prior
nor a learned switch inherits that guarantee.

## Guided championship screen

1,024 complete games, both colours. Against Foundation 1 Guided the new
player scored 49.61% at 2 ms, **50.78% [43.80, 57.77] at the primary 5 ms**,
47.27% at 10 ms and 45.70% at 25 ms. Each used the same 64 opening pairs.
The primary interval includes parity. The ordering by clock is exploratory.
At 5 ms, renewing from A also scored 50.78%. The paired difference was
0.00 pp [−10.80, +10.80]. Equal observed totals do not establish equivalence.

| 5 ms screen against each opponent | Foundation 1 Guided | Foundation 2 Retain |
|---|---:|---:|
| UCT, equal CPU | 67.19% | 67.97% |
| AlphaZero General Direct | 39.84% | 32.81% |
| Edax 4.6 level 1 | 28.91% | 21.88% |

32 pairs per cell on the same opening subset. All three paired differences
include zero. Only UCT was time matched. The neural player was CPU-only,
batch one, warmed, no search. Edax ran one task with its book disabled.
Its CPU estimate includes loading and termination per pair, amortised
over non-pass decisions. Neural charges are Python process CPU around
the forward call. Zero and UCT use native process CPU with credit carried
per side, excluding coordination, process startup and I/O. The actual
Retain means in ms were 2.0002, 5.0002, 10.0002 and 25.0003 head-to-head.
The monitored ladder job consumed 473.56 CPU seconds including setup,
opponents and supervision. The guard paused under machine load. The
separate [Connect Four clock snapshot](results/arena-snapshot.txt) counts
completed pairs only. It has no bearing on these scores.

The Othello policy pair is A (VALUE fit 1, Direct) and B (fit 0, Guided
prior). Before eight empties all Guided arms use B. At each subsequent
non-pass decision Retain starts with A if unbound, otherwise its last
selection. Compare the current policy against two fixed opponent policies
and four seeded random tapes. Switch on a legal non-win paired with a win
for the other policy. Stop on the first witness. Renewal resets to A.
Both use remaining allowance for MCTS. Simulation counts depend on timing.

**Where did the computation go?** Native replay at recorded simulation
counts matched the selected prior, line count and action for 257 decisions
from the first 32 pairs at 5 ms. On the first investigation in each of
these 64 games we also repeated both full and short probes on the same
position at a fresh 5 ms allowance. Both chose the same prior every time.
Short probes took 1.389 ms against 2.091 ms and left room for 2,522
simulations against 1,868, a paired increase of 653 [402, 905]. This
measures volume, without measuring tree depth. Both competitive arms already short
circuit. Retaining the prior itself saved only 71 lines versus renewal
(4,256 vs 4,327 on separate live trajectories).

Substituting renewal on those 257 fixed decisions changed policy identity
36 times, the prior action four times and the searched action three times.
Substituting Foundation 1 changed 197, 40 and 31 respectively. These are
local interventions on Retain's paths at fixed simulations. They do not
recreate the trajectories or time allocation of independent rivals. Next
measure whether changes to the prior displace a losing move before paying
for more probes.

## Direct • Connect Four

Six independent lessons for each of two roles. Each uses 512 discovery
and 256 private qualification cases. A supplied left-to-right tournament
compares actions omitted by both championship policies. A second fit learns
whether to replace A with its winner on separate cases. Features are ply,
landing height, and the two largest and total contiguous counts along four
axes for each colour at each proposed location. Directional counting,
ordering and the fallback to A are supplied. Training uses two policy and
four random paired continuations with matched seeds. Solver results enter
only after prediction export.

All six comparators acquired rules (14 total). Permission produced **zero
nominations** in six fits. The deployed answer remained A on every test.
The rankers nevertheless selected an optimal unused move 50.20% of the
time against 37.27% for uniform unused moves on 1,022 eligible late roots.
This is misleading for repair. A already played optimally on 1,021 of
1,024, and only three positions offered repairs beyond both sources.
All six missed column 4 on the historical example.

With fixed fits on the additional 1,024 quiet middlegames, both sources
missed on 95. On these, the proposal was optimal 32.63% against 30.68%
for uniform choice. The paired advantage of 1.95 pp [−2.50, +6.39]
reversed sign between panels. Results are conditional on the selected
position distributions. The solver measures win/draw/loss optimality
with perfect follow-up. There is no full-game strength claim.

## Direct • Othello

Six frozen initial selectors from Repair learn separate release rules on
fresh descendant positions. At age one to three, reorient six pairs of
sampled outcomes so the current strategy always comes first. Features
are age, policy index, legal count and two local action descriptions.
Private qualification uses the earlier minimum of 16 changed informative
examples in discovery and eight in qualification. The original Learn
consumer handles candidate comparison, evidence and grant decisions,
with the pinned experimental positive search and Core persistence.
Zero supplies data, context, state transitions, reset logic and probes.

All six release fits acquired rules (12 total). None used age. The system
learned conditional switches within a supplied horizon. It did not learn
an explicit duration. Across 1,024 fresh six-empty roots, relative to A,
mean gains and losses were 36.67 and 28.50. Net per fit was +16, +2, +8,
+6, +7 and +10. B alone guaranteed 336 wins, above the learned average of
325.17. Against holding the original choice the difference was +0.13 pp
[−0.45, +0.71]. Against renewing it was +0.23 pp [−0.29, +0.75].
The second panel was more favourable. There is no lossless consolidation.

### One invisible switch, opposite consequences

In the post hoc replay of panel 0 board 194, both sources independently
guarantee victory. Black plays F8, White F1. The learned releases in
histories 0 and 1 both switch A to B while emitting H1. White can now
play A5. History 0 switches back to A and wins with G1. History 1
continues with B, plays A1 and allows G1 for a 32–32 draw. Suppress
changes on agreements and the outcomes reverse. The program checks
every opposing reply for each claimed guarantee. This is a selected
counterexample to treating internal policy changes as irrelevant.
Across 6,144 paired history-root records the permission gained 23
guarantees and lost 29. The six histories share roots.

For Learn, persist the proposed policy identity separately from the
emitted prior and executed action. Log incoming commitment, age, evidence,
withdrawal, search budget and downstream outcomes. Keep this experimental.
A useful next comparison would teach release against the consequences of
continuing the **whole switching policy**, including the next release
decision. The current lessons compare fixed continuations and can reward
transitions that undermine one another.

### Uncertainty and replay

Intervals use mean ± 1.96 standard errors over opening pairs or roots
after averaging fits within each root. They are conditional on the frozen
fits and approximate, particularly for small samples. The 5 ms screen was
primary. Other comparisons are descriptive or exploratory. No scores
were used for training or promotion.

Run from the Foundation checkout with Python 3.12 and rustc.

```sh
python3 foundation/retain/audit.py
python3 foundation/retain/replay.py --all
python3 foundation/retain/tables.py | sed 's/ *$//' | diff - foundation/retain/TABLES.md
```

The offline audit reconstructs offers, checks the seals and Learn receipts,
replays all games in independent Rust rules and checks 32,768 guarantee
streams. The Python replay recomputes the release logic using recorded
VALUE choices and observations. It does not rebuild the underlying VALUE
models or prove opponent identity from game logs. Pons vectors are
archived. To query Pons again use the original solver as in Repair.

For new runs use a separate clean output directory (move the copied
results aside in a disposable checkout). Reuse the [Repair scratch
build and inputs](../repair/README.md), including live work/repair2 fits,
earlier roots, training exclusions and parity files. Use the original
[championship dependencies](../cup/REPRODUCE.md), macOS clocks and
PONS_DIR. No external engine or checkpoint is distributed. The ladder
uses the pinned native adapter and isolates the old opponent import to
avoid a module name collision encountered before the first game.
The original supervised run saved both colours together and checked
them on resume. Timed games will vary.

```sh
mkdir -p work/retain foundation/retain/results
python3 foundation/retain/run.py ladder alternatives test_games duration
python3 foundation/retain/middle.py
python3 foundation/retain/duration.py --intervene
python3 foundation/retain/charge.py
python3 foundation/retain/impact.py
```

Opening seed 7351011, paired seat reversal, alternating eight and sixteen
placements, random cell order per opening. See the [protocol](PLAN.md)
for panel seeds. Each ladder receipt includes its role, rival, time
allowance, root, native source pin and both complete game records.
Per-turn fields are simulations, CPU microseconds, fit, lines and probe
microseconds. Fit 2 means unbound. Forced passes preserve the previous
commitment. Use the independent arena audit for the unrelated clock run.
