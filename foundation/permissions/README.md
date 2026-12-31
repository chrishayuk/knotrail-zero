# What happens when Zero corrects itself twice?

[Three-path replay](Twice.html) · [Executable notebook](Second.ipynb) · [Original plan](PLAN.md) · [Training replication](SEEDS.md) · [Feedback test](FEEDBACK.md) · [Records](results/)

**Keep Foundation 1 Direct.** The best shared limit in development was one
correction. It beat unlimited use on the first independent test by **6.40
percentage points** [4.27, 8.52]. Its advantage over the incumbent shrank
to 0.38 points on a further 512 openings. Six newly trained histories also
failed to establish improvement. Neither primary qualification passed.

## Can the first intervention change the value of the next?

Yes, on individual games, in both directions. The average interaction
remains uncertain. In a fresh factorial test, all 18 frozen fits played
both colours on the same 512 openings. At the first proposal to overrule
the incumbent we either allowed or withheld that change. On **each resulting
path**, we did the same for the next proposal, then returned to the
incumbent. No lookahead or solver entered learning or execution.

| Permission against A | 12 original fits | 6 new fits |
|---|---:|---:|
| Neither | 50.00% | 50.00% |
| First only | 50.38% | 50.24% |
| Next only | 49.43% | 50.34% |
| Both | 48.95% | 50.88% |
| Effect of allowing the next after withholding the first | −0.57 pp | +0.34 pp |
| Effect of allowing the next after using the first | −1.42 pp | +0.63 pp |
| Difference between those effects, 95% interval | −0.85 [−2.95, +1.25] | +0.29 [−1.27, +1.86] |

The original fits had **330** cases where the next permission helped after
withholding the first and hurt after allowing it. **284** showed the reverse.
Fresh fits showed **80** and **77**. These are fit × opening × seat cases
out of 12,288 and 6,144, with shared positions and sometimes identical
policies. They are descriptive counts. Include paths without an opportunity.
The first change alters the next state, available actions and opponent reply
together. We did not isolate a universal harmful feedback effect. This
factorial design measures the next opportunity only. Effects over many
future interventions can differ.

In the replay choose Once, advance to the next fork, then switch to Twice.
Both paths have already changed G4 to E6. Now Black either plays G4 and wins
37–27 or changes to B6 and loses 26–38. Without either correction Black
loses 19–45. This is a selected game against the fixed opponent, panel 2,
root 2, history 1, Black. It establishes no perfect-play guarantee.

## Whole-game qualification

A is Foundation 1 Othello Direct (VALUE fit 1). B is VALUE fit 0. Each
correction uses A's runner-up at 16–40 empty squares. At all other times
A acts, including after a permanent stop. The [source experiment](../consequences/README.md)
trained with A taking over after each isolated change. The human-supplied
operators, observations, proposal ordering, stop menu, objective and screen
are fixed. Zero learned the correction predicates. We fitted a separate
one-threshold stopping rule on complete game credit for each prefix.

Development and private qualification each used 128 paired starts. Two
independent assessment panels used 128 pairs each. We kept all 12 histories,
including the unchanged one, and 19 accepted prefixes plus the incumbent.
Every row uses the same starts. Frozen rules receive actual feedback from
their own moves. Both colours, win 1, draw ½, deterministic legal Othello,
random 8/16-ply openings. Intervals average seats and histories within
opening before using 1.96 standard errors across openings. They describe
opening uncertainty conditional on these fits. No multiple comparison
adjustment. Secondary contrasts are exploratory.

| Deployment | Panel A | Panel B | Pooled score and 95% interval | Better / worse than A |
|---|---:|---:|---:|---:|
| Reject all | 50.00 | 50.00 | 50.00 | 0 / 0 |
| Once | 50.52 | 54.49 | 52.51 [50.53, 54.48] | 1,053 / 887 |
| Three | 48.03 | 50.36 | 49.19 [47.59, 50.80] | 997 / 1,030 |
| Repeat | 46.74 | 45.48 | 46.11 [44.98, 47.24] | 930 / 1,169 |
| Development cap per terminal fit | 49.76 | 51.90 | 50.83 [49.63, 52.03] | 1,016 / 947 |
| Learned stop on terminal fit | 49.38 | 51.73 | 50.55 [49.33, 51.78] | 1,008 / 960 |
| Best whole nominee per history | 49.80 | 50.91 | 50.36 [49.13, 51.58] | 1,041 / 1,007 |
| After private screen | 50.00 | 50.00 | 50.00 | 0 / 0 |

Gross counts compare ordered outcomes over 6,144 cases. A draw replacing a
loss and a win replacing a loss each count once. They measure actual games,
not guaranteed wins. Eight histories favoured once over repeat, three the
opposite and one tied. See [paired effects](results/effects.json) and
[all fits and caps](results/assessment.json). After one use, 4,354 cases
offered another correction. Permitting exactly one more dropped the score
by 3.31 points. That post hoc observation motivated the factorial test above.

### How much could selection recover?

| Fixed-cap menu | Development hindsight | Development choice tested fresh | Fresh hindsight |
|---|---:|---:|---:|
| One cap for all final fits | 51.12 | 52.51 | 52.51 |
| Cap per final fit | 53.37 | 50.83 | 52.69 |
| Prefix and cap per history | 53.78 | 50.62 | 53.00 |
| One best individual prefix and cap | 57.62 | 49.90 | 56.74 |

These maxima apply to the specified fixed-cap menu only. An oracle seeing
the outcome of every stopping point for every seat and prefix reaches
83.26% on assessment. It cannot be deployed. Seven histories (4, 5, 6, 8,
9, 10, 11) had a prefix and cap above 50% on both panels in hindsight.
This does not confirm any selected winner. The development winner, prefix
7 with four uses, fell to 49.90% [46.35, 53.45]. Across histories even
perfect retrospective prefix and cap selection added only 0.50 points
over one use on this examination.

On development the threshold search considered both directions of empirical
octile cuts on previous use count, empties, score gap, local vote and
threshold distance. One use required when available. A stop is irrevocable.
Nomination also considered all integer caps including zero and unrestricted
use across every prefix. Ties prefer simpler caps then earlier revisions.
Eleven positive nominees, four above parity privately, **zero admissions**
under the lower-bound rule. This fails qualification. A conservative screen
can discard a useful change with 128 pairs. No causal claim about screen
quality follows from preserving the incumbent.

## Player versus training procedure

* Independently nominated history 11, repeated, scored **49.41% on both
  512-pair panels** against A, pooled [47.51, 51.32]. The difference vs
  once was +0.05 pp [−2.62, +2.71]. On the first 128 pairs of each panel
  against B it scored 48.24%, a change of −1.86 pp [−7.47, +3.76] from A.
  The earlier external 52.27% was exploratory motivation. No pooling.
* Six new histories, 353012–17, used 512 discovery and 256 private examples
  each through the original Core and Learn consumer. Nine of 60 proposals
  passed local qualification. The six final players scored 50.00, 49.80,
  48.63, 44.63, 50.00 and 50.00% under repeated use. Mean **48.84%**
  [47.42, 50.26] on 256 further pairs. Once 50.29% [48.83, 51.76],
  three 49.53% [48.13, 50.93]. Once minus repeated +1.45 pp
  [−0.45, +3.35]. Fits 12 and 16 learned the same rare rule, feature 14
  above three, each firing six times in 512 games. Fit 17 accepted nothing.
  Fit 11 repeated on these starts scored 52.05% [48.16, 55.94].
* These are replications of one procedure around a shared frozen policy.
  They do not measure competition against unrelated opponents or learning
  starting from scratch. No promotion, championship or website change.

## Qualification boundary for Learn

[Records](results/scope.gz) link each nominee to its original Core revision,
lesson digest, accepted and rejected entries, dependencies, qualification
evidence, private result, activation scope, actual scoring permission,
continuation, opponent and source pins. [Boundary check](boundary.py)
requires requalification on any mismatch, including changed repetition or
compatibility. This is a local batch example, with no production grant.
Eligibility to participate in discovery stays separate. The consumer owns
legal play, candidate features, costs and objectives. A useful shared
contract would key evidence by the deployment programme including its own
feedback. Language consumers could compare teacher-forced and generated
continuations independently. This experiment supplies no language evidence.

**Next test.** Train paired policies with identical nomination budgets and
examples. Score candidate changes under the exact allowed future policy in
one arm and incumbent continuation in the other. Cross both fits with once
and repeat permissions. Keep the one-use rule, fallback rate, individual
history variation and whole-game transfer as controls.

## Reproduction

Run from the Foundation worktree with Python 3.12 and rustc. The notebook
uses only the adjacent records. These offline commands check pins, terminal
paths, branch points, paired statistics, nomination and screening.

```sh
python3 foundation/permissions/verify.py --offline
python3 foundation/permissions/feedback.py --offline
python3 foundation/permissions/effects.py
python3 foundation/permissions/boundary.py
python3 foundation/permissions/story.py
```

Full regeneration needs the prior [Consequences](../consequences/README.md)
workspace, native VALUE adapters, pinned Learn experiment, local Rust
consumer and macOS monitoring tools. In a disposable copy with fresh
work/permissions and intact prior workspaces run these in order.

```sh
mkdir -p work/permissions foundation/permissions/results
python3 foundation/permissions/run.py generate
python3 foundation/permissions/permission_scores.py
python3 foundation/permissions/run.py select_fit assess replicate seeds verify feedback
python3 foundation/permissions/check_feedback.py
python3 foundation/permissions/story.py --live
python3 foundation/permissions/graphs.py
```

The original 768 archived paths matched. Rust checked 175,833 recorded
references to 72,079 distinct terminal histories and 14,469 distinct paths
in the factorial test. Python independently drove the policies through 88
games and 288 factorial paths using native VALUE observations. It also
replayed all three demonstration paths. The offline browser test passed
at 1440×900 and 390×844. The supervisor recorded about 387 CPU seconds
including monitoring over seven successful stages. This excludes auxiliary
checks, archiving and a failed startup due to a module-name collision,
resolved before private games. No timed-performance inference. The
[separate clock snapshot](results/clock.txt) counts complete pairs only.
