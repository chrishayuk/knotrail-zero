# What carried over to Othello?

**The original move learner acquired useful location preferences in
Othello. The original discovery method based on missing shapes found
nothing.** Both results matter. They identify which parts of Zero can
travel between games and where its assumptions stop working.

[Othello experiment](othello.md) · [Inspect one decision offline](term-view.html) ·
[Search controls](controls.md) · [Replication guide](reproduce.md) ·
[Evidence](records/)

## Zero IV baseline

The Othello adapter implements the rules, including changes of ownership,
passes and final scoring. Training supplied no strategic features or
preferred squares. We checked the original discovery source and eight
Zero modules against frozen sources. We did **not** port the complete
Championship II player. Its incremental value update assumes a single
new stone, and the championship filter is specific to Connect Four.
The earlier template learner and the shape miner can be tested separately.

* Across three random histories, each of the 13,019,541 possible
  same-colour shape families had appeared in an unfinished board by
  game 512. No rule survived. The identical miner still recovered the
  three Connect Four shapes in the offline replay.
* Across 4,608 distinct games of rollout self-play the policy experiments
  varied the teacher budget. The move policy had one training revision
  per history. Direct used zero simulations. In the six fits taught
  with 1,024 simulations, the probability of choosing a corner when
  another option existed ranged from 61.65% to 98.04%. Uniform choice
  averaged about 16%. These measures use only post-training inspection.
* Privately removing terms that can fire only at corners hurt all six
  policies, by 11.59 points on average. The additional harm over
  same-size random removal depended heavily on one policy. The small
  preference for restricting replies largely vanished in matched
  comparisons. Claims about discovering mobility or stability would
  go beyond the evidence.

### Can it beat conventional search?

On the same 256 paired openings per row, with random tie breaks, the
mean scores of the first and replication sets against 30-iteration UCT
were as follows. Each cohort contains three independently fitted players.

| Placements before handoff | Initial cohort | Replication |
|---|---:|---:|
| 8 | 53.61% | 36.75% |
| 16 | 49.54% | 32.10% |

On the predeclared replication panel after sixteen placements the
players averaged 81.51% against uniform random and 17.12% against
UCT 100. They improved over a policy with no terms. **A dependable
advantage over UCT 30 did not replicate.** The intervals in the
[experiment](othello.md) describe uncertainty over openings for these
particular policies. Training-run variation is much larger.

A crossed refit showed how misleading a good run can be. On the two
selected extremes, swapping only the learner seeds changed the scores
from 64.84% and 12.79% to 51.27% and 52.44%. On four other histories
the apparently stronger seed led only once. See the
[replication](othello.md#results-on-fresh-positions). The next Othello
test should compare how well validation loss and independent game
results choose among revisions learned from identical experience.

## Connect Four controls for a public account

In the historical [Championship II](../../results/championship2/README.md)
the frozen implementation won 58.45% of available points at one CPU
second per move against an independently trained ARENA opponent.
The control study changes how confidently we can attribute that win.

| Test against ARENA Guided | Championship II | Plain UCT | Paired difference, points (95% interval) |
|---|---:|---:|---:|
| 100 simulations each, 68 starts | 32.35% | 14.71% | +17.65 [9.49, 25.80] |
| 25 ms, 68 starts | 46.32% | 50.74% | −4.41 [−14.26, 5.43] |
| 1 second, 33 starts, exploratory combined | 58.33% | 55.30% | +3.03 [−8.99, 15.05] |
| Native opponent at 25 ms, 96 starts | 46.09% | 44.79% | +1.30 [−6.72, 9.33] |

We also replaced the Python opponent with a native CPU implementation
of the same checkpoint. Its 100-simulation search ran about 4.9 times
faster on the check set. The one-second rematch scored 54.17% for
Zero over 48 games [44.53, 63.80]. There was no corresponding one-second
native UCT run. The [six-arm results](controls.md) support a contribution
from learning at a fixed iteration count. The clock results remain
compatible with an important role for throughput alone.

For a public demonstration, lead with the learned distinctions and their
causal tests. Keep speed, the particular opponent and measured strength
explicit. The [local review](review.md) includes related work, limitations
and recording notes. The [offline source kit](zero-discovery.zip) covers
the two original discovery steps from recorded observations and a frozen
filter. It excludes the training pipeline for the full champion.

## Seven questions from Zero III

1. **When is more reasoning worthwhile?** A learned selector for additional
   simulations reached 92.63% on the familiar public solver panel versus
   91.93% for even allocation at the same total simulations. Its gain on
   fresh self-play was only +0.064 points [−0.072, +0.199]. It did better
   on the shifted panel, but had no clear advantage under pooled CPU time.
   [Search allocation and interventions](thinking.md)
2. **Can Zero distrust earlier knowledge?** Counting both benefits and
   damage led to suppressing the last two of five updates. This improved
   short-horizon performance slightly. Prediction of damage alone also
   flagged many useful search corrections. No reliable per-position
   fallback to Direct emerged.
3. **Does previous learning reduce discovery cost?** A relation learned
   from a successful pair narrowed the follow-up to 12 of 189 candidates.
   It recovered the same choice on all three complete histories. This
   reduced candidate comparisons 15.75-fold within a restricted task.
   We still generated the full matrix for controls. Execution sharing
   separately reduced time for a five-clause programme by about a quarter.
   [Organisation and compilation](composition.md)
4. **Can computations build upon one another?** Three histories chose the
   same first disjunction over learned shapes. One new guarantee requires
   their combination. Independent replay visits 193 decision boards and
   all 187 terminal paths. Later clauses diverged. This demonstrates a
   further level of reuse within a supplied language. It gives no estimate
   of how far the process can continue. [Replay](witness.py)
5. **Can acquisition preserve existing abilities?** On 384 selected roots,
   the first rule retained all 119 entry guarantees and gained three.
   The next lost 12 of the original 119 and gained 15 relative to entry.
   The first rule also reduced full-game score against ARENA Direct from
   37.70% to 31.84% on the same 128 paired starts. Its short-horizon
   gains failed the competitive test. Historical novelty is unknown.
6. **What keeps Zero behind ARENA Direct?** An external referee audited
   22,905 decisions in all 1,024 Direct games. Of the 148 match points
   below parity, 104 came from moves with 12–25 stones already on the board.
   On those consequential positions generated on Zero's turns the gap
   was 9.60 points, much larger than the public 0.79-point gap. A bounded
   six-ply objective lost information about later outcomes.
   [Full accounting](direct.md)
7. **What generalises?** The occupancy vocabulary can learn useful
   boundary-sensitive preferences in a game with ownership changes.
   Its absence test depends on the observation supplied. Qualify both
   the learner and the behaviour it produces. A low validation loss,
   stronger short-horizon choices and successful whole games are
   separate measurements.

## Scope and safeguards

All changes stay in the local research study. No championship, public
website, adjacent research project or production player was updated.
The [protocol](protocol.md) records a concurrent Git metadata rewrite
and verification of both tagged file trees. Solver values were used for
assessment only. The administrative split check excluded the reserved
256 opening identities. No reserved match entered the study. Repeated
use of public panels makes these secondary diagnostics. No candidate
qualified for a new full championship.

We deferred new Othello primitives, Go, chess, new neural training,
a full online search scheduler and cross-turn tree reuse. The current
CPU study tests continuation of one tree within a decision. The Othello
baseline tests learning from scratch. Nothing in it depends on trained
Connect Four policy weights.

## Reproducibility and resources

The [replication guide](reproduce.md) covers independent rules checks,
training and match generation, CPU controls, the archived replay and
the Rust and Python tests. The study used Python 3.12.2 and Rust 1.98.0.
To check the contents of the local evidence bundle from this directory,
run `shasum -a 256 -c SHA256SUMS`. Open [term-view.html](term-view.html)
locally to inspect a move and switch one term off. No server, external
assets or model download are needed for this intervention.

The schedulers used up to two low-priority CPU workers, one thread
per compute task, niceness 17 and no GPU. The [monitor](records/monitor.csv)
records samples and state transitions with anonymous group IDs. Free space
on the shared volume reached 64 GiB. The highest sampled resident size
of a study group was 2,687 MiB and all sampled pressure levels were normal.
These are sampled sizes, not peak measurements. The guards paused their
own workers more than 200 times in response to concurrent workloads.
Wall times on a shared host should be treated cautiously.

The local work directory used about 152 MiB and the study directory
about 9 MiB including archived evidence. The existing Cargo target
directory is shared across experiments and is excluded from both figures.
Rust checks passed for the study (eight tests, two diagnostic exporters
ignored) and the standalone rules tests (four including the shared RNG).
Formatting, Clippy and Ruff passed. An independent interpreter checked
the displayed move totals and the toggle produced H1 and A1 in the
scripted replay. This research artefact has no production integration.
