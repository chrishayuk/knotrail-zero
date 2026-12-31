# What did Zero see?

Zero found new ways to read its existing Othello computations. **Those
readings did not reliably tell it when to change moves.** Investigating
both moves helped when later games followed the same opponent protocol.
That advantage was inconclusive under a disjoint-reply challenge.

[Three boards with live gate replay](Observe.html) · [Executable notebook](Observe.ipynb)
· [First protocol](PLAN.md) · [Search registration](SEARCH.md)
· [Replication](REPLICATION.md) · [Counterbalanced control](CROSS.md)

## One opportunity per game

We froze source 1 from Judgement and Foundation 1 Direct A (VALUE fit 1).
Play both colours from random 8- and 16-ply starts. Take the first
eligible disagreement with 16–40 empties. Keep A's move or switch once.
Both branches then run A with no further corrections, even after a refusal.
Score a win as one, draw as half. Credit is switch minus keep for the
acting side at game end. The objective is sampled playing strength.
There is no solver in discovery, fitting or assessment.

For each choice, record deterministic play against A and eight additional
pairs of complete games. After the decision, the opponent samples a uniform
legal move with probability 1/8 on each turn and otherwise plays A.
A pair shares random draws by relative ply. Different pairs use separate
streams. Repeated draws can produce the same path. This opponent and this
one-use permission delimit the evidence. Returning A's move after granting
permission reproduces the withheld path. There is no meaningful share to
redistribute among rival computations in this gate.

We excluded earlier registered opening groups under symmetry and kept both
colours together. Each of eight independent feature and gate fits has 64
paired discovery starts and another 64 private teaching starts. The frozen
proposer and A are common to the fits. This does not establish independence
of every ancestral board or transposition. Every subsequent examination
uses 512 additional disjoint paired starts across two panels. Tapes, fits
on common test boards and individual moves are never pooled as independent
games for uncertainty.

## OBSERVE-001 and 002 • Is there a repeatable distinction?

Discovery correlation between the first and last four paired credits
was 0.338. On the [first unseen examination](results/fresh_stability.json)
it was **0.359** [0.292, 0.420], bootstrap over paired starts. Of 1,021
offers, 330 had the same nonzero sign, 150 reversed and 541 tied in at
least one half. Given a positive first half the next four averaged +0.125
game points. Given a negative first half they averaged −0.119.

Across **different openings** sharing the four coarse bits we found
51,494 pairs of offers with opposite first-half signs. In 12,619 pairs
both signs recurred in the next four games per arm. These pairs share
observations extensively. They describe collisions, not a sample size
for an independence test. The four bits cannot separate all the recorded
consequences. Neither eight sampled games nor the hindsight ceiling tells
us the true expected outcome of any particular switch.

## OBSERVE-003 to 006 • Where to look

Zero enumerated 4,572 observations from 254 frozen VALUE feature maps,
nine symmetry orbits around the two moves and both directions of strict
count comparison. It selected eight distinct tests using residual
association within coarse cells, then four combinations from 56 pairwise
AND/XOR candidates. The operator language, field extraction, objectives
and search procedure were supplied. The maps, offsets, comparison
directions and compositions were selected from discovery evidence. Of
64 basic readings selected, 59 looked away from the move itself.

The experimental Learn worker d213afee selected among 79 projections
of up to two bits on the private starts, using held-opening-group credit.
We retained all shortest tied optima. Rank by the mean available estimate,
zero when absent. For online use every selected projection must give a
positive estimate. Two fits used composed bits and one selected the pooled
mean. The other five selected original readings. The relations baseline
weighted private neighbours by exp(−Hamming distance / 2) on all 12 bits.
This is a supplied similarity rule on learned readings.

### Independent primary comparison

Within each batch of 16 paired openings allocate the nearest 25% of
offers, averaging boundary ties. Compare against the expected score of
uniform allocation at the identical count. The denominator includes games
with no offer. Scores below are percentage points, using all eight outcome
pairs. Equal grants do not imply equal discovery cost.

| Ranking | Advantage over uniform |
|---|---:|
| **Learn on discovered readings and composition** | **+0.0014** |
| Learn on four coarse bits | +0.007 |
| Centre-only readings | +0.019 |
| Eight parents only | −0.097 |
| Twelve uncomposed readings | −0.067 |
| Matched random readings | +0.119 |
| Search with shuffled discovery labels | +0.139 |
| Ridge on 15 local observations | −0.002 |
| Ridge on learned bits | −0.140 |
| Shared activation neighbours | −0.087 |
| Smallest incumbent gap | +0.468 |
| Hindsight on the measured outcomes | +7.963 |

The primary interval over 32 batches was [−0.149, +0.151] and across
eight fits [−0.209, +0.212]. Panels gave −0.145 and +0.148. The registered
test failed. The gap comparison also includes zero. Hindsight selects
on its own outcomes and can exploit sampling noise. These are different
populations and permissions from the earlier judgement ceilings.

## OBSERVE-007 • Complete games and investigation

With the actual online rule against deterministic A, the mean score was
**49.87%** [49.03, 50.70] on 1,024 games per fit. Across fits, an average
368.625 grants gained 66.625 wins and lost 68 of 499 incumbent wins.
Retention was 86.37%. These are game wins against A, not minimax guarantees.
The independent challenger failed. Foundation 1 remains unchanged.

In a secondary test rank by four paired continuations and score **only the
next four**. The advantage over matched uniform was +3.645 pp [2.934,
4.357]. In [report.json](results/report.json) use investigate.later_vs_random.
The generic gain field includes the tapes used to rank and is ineligible
as a prospective investigation result.

### New openings and new replies

After freezing eight additional Learn gates on private first-four outcomes
with last-four targets, we ran the [registered replication](results/challenge.json).
All 1,019 offers qualified for both tests. Force the first nontrivial
opponent reply in each arm to come from different random halves of legal
replies during investigation and evaluation. Later play resumes the
same perturbation. We checked the actual reply separation on every arm.

| Advantage in pp at 256 grants | Ordinary perturbation | Disjoint first replies |
|---|---:|---:|
| Four paired investigations | +3.232 [2.119, 4.345] | +0.464 [−0.469, 1.398] |
| Learn on investigation outcomes | +2.167 | +0.253 |
| Frozen search-free ranking | +0.231 | −0.007 |
| Hindsight on held-out outcomes | +10.237 | +9.004 |

Investigation cost eight simulated paths, averaging 290 additional plies
per offer in the ordinary protocol. The split-half correlation fell from
0.359 to 0.037. The ordinary minus split contrast was +2.768 pp [1.472,
4.064]. The split test failed its positive lower bound and panel criteria.
It also changed opponent behaviour by forcing a reply drawn uniformly
from a subset. The difference cannot be assigned entirely to reply reuse.

On a [third fresh examination](results/cross.json) with 1,021 offers we
crossed each of two probe sets with both independently sampled evaluation
sets, giving identical marginal weights to every ranking and outcome.
Same-set advantage was +1.003 pp [0.392, 1.615]. Opposite-set advantage
was +0.248 [−0.370, 0.866]. The paired difference was **+0.755 pp
[−0.240, 1.749]**. Both panels were positive, but the registered contrast
was inconclusive. A positive result in one condition and an inconclusive
one in another do not establish a difference between them.

## A useful failure to inspect

In history index 1, the selected projections read bits (2,9) and (7,11),
zero-based. Bit 7 counts channel 40 hits four squares away. Bit 9 combines
bits 5 and 7 by XOR. On the [three selected cases](results/examples.json)
the original four inputs read 0100. The new readings separate case 2
from case 1. Cases 1 and 3 both read 000000010100. The gate grants both.
Suppressing bit 9 withdraws both grants. The first switch helped in both
halves and the third hurt in both. No deterministic function of these
twelve bits alone can give those two recorded labels different answers.
The examples were selected after assessment and establish no population
claim. The viewer recomputes the gate on recorded evidence.

For Learn, preserve origin groups, the producer, eligibility and costs,
which observations were queried, grants, exact continuation permissions
and the two opponent sampling distributions independently. A useful
next experiment would compare equal-cost investigations that deliberately
cover diverse replies against repeated samples from one opponent, assessed
on new openings and separately frozen opponents. Evidence from the same
trajectory can overstate what a judgement transfers to another trajectory.

## Reproduce

Open Observe.html locally or execute Observe.ipynb from this folder or the
Foundation root. Its code uses the Python standard library. From the root
with Python 3.12, NumPy and Rust, run

```sh
D=foundation/observe
python3 "$D/audit.py" --offline
python3 "$D/examples.py"
python3 "$D/view.py"
```

The offline audit reconstructs discoveries, credited outcomes, estimates
and registered comparisons. A separate Rust referee checks all distinct
paths. The full audit removes the offline flag and also requires the
local origin exclusions, the pinned experimental worker and compressed
Core snapshots. It reopens all 64 gates, compares 65,328 decisions and
checks exact opening reconstruction. [Audit counts](results/all-audit.json).
The original primary and replication receipts are preserved separately.

For full local regeneration in a disposable copy, provide the original
work/ancestry/native Rust sources and work/ancestry/excluded.gz and point
LEARN_AUTHORITY at the pinned worker. Move the copy's results to a reference
directory first, then create empty foundation/observe/results and
work/observe directories. Run each script below in order from the root.
Compare behaviours and records separately from machine-specific CPU times
and database identities. The worker and local databases are private.

```sh
for step in discovery stability probes private learn exam qualify investigation replicate challenge
do
  python3 "foundation/observe/$step.py" || exit 1
done
python3 foundation/observe/cross.py --run
python3 foundation/observe/examples.py
python3 foundation/observe/audit.py
```

The 64 Core snapshots occupied 10,690,560 bytes raw and 661,092 compressed.
The fit calls including reopen took about 6.46 CPU seconds in total,
excluding simulation, feature construction and later replay. Centre,
flat and composed searches enumerate 508, 4,572 and 4,628 candidates
respectively. The matched random and label-shuffled controls use the
same candidate width as composition. The first primary scoring attempt
stopped on a coarse-input reader expecting the withheld sixth field.
It was corrected to read only pre-outcome fields, with identical models,
game records and protocol. A later verification import collision was
fixed by qualifying the local module name.

Run the backup via `bash foundation/observe/backup.sh`
at the Foundation root for private local recovery. It creates a history
bundle with both championship tags, restores a bare clone and replays
the audit, notebook, demo generation and native clock records. A local
duplicate cannot protect against loss of the physical disk.
