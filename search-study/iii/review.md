# Why you might not be impressed

Local editorial draft. Keep the archive and the research branch private
until a separate release review. No changes to the public site.

## Did the programme just search faster?

It searched a lot faster. [Championship II](../../results/championship2/README.md)
records **58.45%** at one CPU second per move over 1,024 games, including
85 draws worth half a point each. The median move used 710,446 simulations
for Guided and 1,800 for ARENA. A simulation can revisit a finished position.
The counts do not measure comparable amounts of work. On the same starts,
at 16 simulations each, Guided scored **31.54%**. With search off on both
sides Direct scored **35.55%**. Those last two comparisons favour ARENA.
The championship answers which of these implementations scored more points
under one clock.

In a [smaller paired comparison](controls.md) at one second, ordinary
rollout search scored 55.30% and Championship II scored 58.33% against
ARENA. Their difference was +3.03 percentage points with a 95% interval
from −8.99 to +15.05. At a fixed 100 simulations, II beat the plain
search score by 17.65 points. Learned guidance helped at that iteration
count. The pilot leaves its role in the timed win unresolved.

## Was the opponent slowed down?

Both players had a one-thread process CPU budget, with excess time charged
to the next turn. Zero ran in Rust. The other player used an independently
trained ARENA checkpoint with a local Python search and PyTorch CPU inference.
We also ran a [native CPU implementation](controls.md#native-arena-runtime)
of the opponent. Its 100-simulation search ran about 4.9 times faster
on the check set, with all 96 tested decisions preserved. In a small
one-second comparison Zero scored 54.17% over 48 games with an interval
of 44.53–63.80%. This measures a specific pairing on a shared Mac. A different runtime, GPU,
batch size, search or machine could change it. This was never a match against
DeepMind's AlphaZero.

## Did you give it the answer?

The simulator must know when the game ends. The shape learner received two
occupancy masks from just **before** each last move. That sampling decision
carries information. We supplied sets of two through six same-colour cells,
translation, reflection and a test for frequent partial matches. Of 1,296,603
candidate shapes, three passed. They expand to 69 placements. The same
language fails at Connect Seven. The [418,208 placement checks](../../results/represent2/README.md)
come from a separate REPRESENT test.

For the second discovery we provided counting operators, the earlier filter
and experience with short continuations. The learner chose to count distinct
playable cells. Two lines ending at one cell can both disappear after a
single reply. Two different cells can demand different replies. In a selected
set of changed decisions we replayed [61 defeats of the earlier player](../../results/discover/README.md)
and verified wins against every defence for the revised player. This count
does not estimate the frequency of improvements in ordinary play.

## Isn't this a linear model?

Some of it is. A weighted sum of binary pattern matches can be implemented
as a linear layer. The question here is how the input patterns, distinct-cell
operation and decision filters were chosen. They are inspectable, removable
parts of an executable player. This does not show that a neural model could
never implement the same functions.

## Hasn't this been done before?

There is substantial prior art. [Lucas](https://repository.essex.ac.uk/3820/)
studied n-tuple value functions in self-play Othello. [Thill, Koch and Konen](https://www.gm.th-koeln.de/~konen/Publikationen/ppsn2012_RL-CFour.pdf)
used n-tuples in Connect Four. [Buro's account of Logistello](https://www.sciencedirect.com/science/article/pii/S0004370201000935)
describes learning features for Othello search. [Muggleton's work on inductive
logic programming](https://www.doc.ic.ac.uk/~shm/Papers/ilp.pdf) addresses
learning rules with background knowledge. [Inductive general game playing](https://logic.stanford.edu/ggp/chapters/chapter_20.html)
asks how to infer rules from examples. The narrower experiment here follows a
specific distinction from training evidence through its removal and tests the
consequence against every legal defence. We make no priority claim.

## Didn't somebody solve this game in 1988?

Yes. [Allis showed a first-player win](https://tromp.github.io/c4/connect4_thesis.pdf).
A solved environment lets us ask exactly what a decision costs. To prove a
particular player's guarantee, we still have to follow its actual decisions
against every reply. Knowing a perfect player could win is insufficient.

## What do you mean by intelligence?

Here we measure a decision, a complete winning strategy or a game score.
Learning a recurring shape in these experiments gives no general guarantee
about unrelated tasks.

## Can I rerun the learning?

The local [reproduction kit](zero-discovery.zip) and its
[instructions](kit/README.md) cover the shape-mining and
follow-on predicate fits, with no dependency on model downloads. It starts
with sampled games and a frozen earlier filter. It does not reproduce all
training of the championship scorer. Confirm availability before promising
a public download.

## Did you cherry-pick the player?

Selection matters. In the [original replica comparison](../../results/championship/README.md)
the three Direct scores against MCTS 100 were 38.61%, 44.79% and 55.53%.
The best was 10.74 points above the median. Those were earlier players.
For DISCOVER all three training streams chose the same rule with 447, 422
and 459 qualifying examples. The first stream was nominated before fitting.
The newer championship's 512 opening pairs measure one frozen player's
performance. They do not represent 512 independent training runs.

## Recording notes

**I Built an AI Without Neural Networks**

Start with the previously defeatable position. Let the audience choose a
reply, restore one learned test, then show the two cells that need blocking.
Explain immediately that the simulator knew when to end games and show
exactly what the shape learner saw. Follow with the three masks, the
six-cell limit and the failed seven-cell case. End with all three ARENA
comparisons and the hardware caveat. Keep the tactical proof and timed
victory separate. They answer different questions.
