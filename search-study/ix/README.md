# Zero IX · Who chooses the next board?

[Step through a real fork offline](Experience.html) · [Run the notebook](Experience.ipynb) · [Experience provenance for Knotrail Learn](experience-provenance.md) · [Reproduce the evidence](reproduce.md)

**Zero changed what it experienced. It did not reliably improve its own development.** When two learners started identically and followed different paths, their choices later differed on about a third of ordinary boards. Selecting branches by actual play helped in one experiment. New qualification games changed eleven of the twelve selections. None of the nine curricula increased the aggregate number of guaranteed wins over the starting players.

## 001 · Isolate the experience

The earlier [VIII crossover](../viii/README.md) let two different starting players generate streams, then gave each starting model both streams in separate branches. Holding the recipient fixed, ten lessons produced 34.13% disagreement [25.39, 42.88] from the intact recipient and 34.62% [25.03, 44.21] from the refit. These are reanalysed historical observations.

IX began every method from the same VII future checkpoint within each of twelve histories. On the first board in history zero, the active player chose H1. Random exploration chose G1. The subsequent UCT 64 search gave H1 nine visits and G1 three, with F1 leading at ten. Both records contain the identical initial teaching target. Across all 1,440 matched starts the next boards differed 1,296 times. At lesson ten, self-play and random-move training disagreed on 31.54% [24.08, 39.01] of 256 fresh ordinary decisions, up from zero at entry. The observation generator alone was assigned differently. Later fitting can amplify the divergence.

## 002–006 · What was missing, and could Zero seek it out?

The eight fresh arms screened four possible ten-placement paths per starting board before requesting teaching labels. The historical replay arm reconsumed a stored stream. All received 120 observations per lesson, the same private qualification partition, 64 candidate proposals, eight jointly proposed updates and three private rates. A held update preserved the policy. The challenger and teacher used separate random streams and budgets but shared rollout UCT. See the [primary protocol](protocol.md) and [receipt schema](experience-provenance.md).

* A frozen entry scorer measured exposure via 48 binary activations at its preferred move. Self-generated paths covered an average of 1,124 distinct signatures in 1,200 observations. Of 1,118 in historical replay, 1,068.5 were absent from self-play on average. Earlier starts differ here, so this measures sample coverage. A missing signature alone proves no skill was lost. Exact signature overlap with the endgame sample averaged under one per history for every method. The training paths ended much earlier. This representation is too sparse to diagnose which specific absences cause forgetting.
* The novelty rule used the evolving scorer during selection. Measured afterwards with the common frozen scorer, it covered 1,064 signatures, below self-play. Novelty preserved 3.25 more guaranteed wins per history than self-play [0.93, 5.57]. Mixing historical and current players preserved 3.08 more [0.16, 6.01]. Both are exploratory comparisons among many. Both fell short of the entry count.
* Selecting for disagreement raised committee splits from 37.4% to 50.0% of observations. Selecting for challenged unanimity raised those challenges from 52.6% to 67.7%. On the 9,753 challenged cases the larger search gave the challenger more visits in 3,691, the unanimous choice more in 4,822 and equal visits in 1,240. Both can trail another move. Challenge and uniform path selection finished with the same aggregate guarantee count. These selectors choose among supplied paths. No autonomous board synthesis or independent proof of the challenger's correctness is implied.

## 007–008 · The registered test

A linear ridge estimator fitted on the other six histories predicted improvement in private imitation loss from lesson descriptors. Selection applied this estimate to individual paths. The sign on novelty changed between fits. On the two held-out sets of 420 control lessons, squared error exceeded the constant training-mean predictor by 9.4% and 5.9%. Correlations were −0.084 and −0.104. Credit assigned to a whole lesson may be misleading for individual paths.

**The learned curriculum added 1.00 guaranteed win per history versus uniform path selection [−1.10, 3.10].** Six histories led, two tied and four trailed. Versus entry the change was −2.08 [−5.19, 1.02]. Neither required improvement was established. Every guarantee below is a history–board identity. Each row spans the same 12 × 512 six-empty roots. Of the 512, 278 were theoretically winning. First-action accuracy accepts any move with optimal win/draw/loss value. The complete-strategy check fixes all subsequent Zero choices against every legal defence.

| Curriculum | Accepted / 120 | Original held at end | Original never lost | Final additions | Final guarantees | First move | UCT 100 pilot |
|---|---:|---:|---:|---:|---:|---:|---:|
| Unchanged | — | 2,048 | 2,048 | 0 | 2,048 | 88.69% | 52.21% |
| Current player | 52 | 1,943 | 1,917 | 59 | 2,002 | 88.23% | 47.66% |
| Random legal moves | 44 | 1,923 | 1,887 | 80 | 2,003 | 87.91% | 37.63% |
| Uniform path | 56 | 1,946 | 1,911 | 65 | 2,011 | 88.09% | 43.10% |
| Historical mix | 55 | 1,963 | 1,933 | 76 | 2,039 | 88.35% | 44.79% |
| Novelty | 54 | 1,972 | 1,927 | 69 | 2,041 | 88.41% | 45.57% |
| Disagreement | 52 | 1,971 | 1,935 | 67 | 2,038 | 88.67% | 40.36% |
| Challenge unanimity | 50 | 1,940 | 1,906 | 71 | 2,011 | 88.07% | 42.32% |
| Archived replay | 57 | 1,946 | 1,919 | 66 | 2,012 | 88.07% | 44.66% |
| Learned selector | 46 | 1,947 | 1,915 | 76 | 2,023 | 88.22% | 42.19% |

The learned selector made 100 first acquisitions, 54 recoveries and 179 losses across steps. It held 95.07% of entry capabilities at the end and 93.51% continuously. Across all 466 accepted steps, 158 increased guarantees, 85 broke even and 223 decreased them. Only 20 had a first acquisition and zero loss. The private imitation criterion admitted substantial interference. Of 2,048 original identities, 1,772 survived in every final curriculum, 270 survived in some, and six disappeared in all. The union is a hindsight diagnostic. A single policy may be unable to combine those wins.

[Full trajectories](results/trajectories.gz) · [Paired comparisons and curves](results/summary.json) · [Exposure](results/coverage.json) · [Branch intersections](results/diagnostics.json)

## Follow-up · Can Zero recognise a good curriculum after playing it?

After the primary result we [registered an outcome comparison](outcome-protocol.md). We played every endpoint against UCT 100 on 16 private opening pairs per history and locked the best of nine. We then tested on 32 fresh pairs. We [repeated both stages](replication.md) with new openings and random streams. All scores below use both colours. The comparator is the exact average across nine endpoints, equivalent in expectation to choosing a whole curriculum uniformly. A different control above chose one path at random inside each group.

| Selection | First fresh tournament | Repeat fresh tournament |
|---|---:|---:|
| Unchanged entry | 50.85% | 51.76% |
| Random curriculum expectation | 45.50% | 44.42% |
| Largest summed private imitation gain | 44.27% | 41.28% |
| Winner of first private games | 51.17% | 48.50% |
| Winner of repeated private games | — | 46.74% |
| Allow entry to veto the corresponding winner | 52.41% | 48.83% |

The original selection beat random curriculum choice by 5.67 percentage points [3.46, 7.88] and imitation selection by 6.90 [2.31, 11.49]. Relative to entry it gained only 0.33 [−4.97, 5.62]. On a different 512-board panel it lost 2.83 guarantees per history relative to entry [−4.96, −0.70].

The original frozen choices still led random by 4.08 points [0.87, 7.29] on the repeated test. **Repeating the selection procedure picked the same curriculum in just one history.** Its lead over random was 2.32 [−2.33, 6.97] and its difference from entry was −5.01 [−12.28, 2.26]. Using each learner's own repeated selection led using the other eleven histories' choices by 2.46 points [−2.21, 7.14]. Within base groups 710 of 13,824 permuted assignments did at least as well. That diagnostic depends on exchangeability. The veto kept entry twice in each run.

The distinction matters. Keeping a lucky or informative set of decisions can survive fresh games even when the procedure that made them is unstable. These tests reused the same learners. They establish no reliable advantage from autonomous curriculum construction. They also cost nine complete branches each plus qualification. No model has been promoted.

## Verification and limits

The [locks](results/lock.json) preceded exact examination. Independent array-board checks verified all legal first-action values on both solver panels. On the 168 history–root pairs where the primary arms differed on a guarantee, an independent traversal using only compiled action scores reproduced both outcomes over 1,927 terminal lines. Across the pilot, two private tournaments and two fresh tournaments we replayed 26,880 complete game records. UCT responses were shared at matching states within a paired comparison. The learner itself did no inference search.

Intervals are paired Student 95% estimates over twelve history differences, conditional on three inherited bases, shared panels, two overlapping cross-fit procedures and the tested opponent. The two selector fits train on disjoint halves but share experience with the opposite evaluation cohort. These intervals do not account for fitting uncertainty, shared ancestry or multiple exploratory comparisons. Thousands of boards and matches do not supply thousands of independent learners. The repeated study isolates game sampling only.

[Component costs](results/costs.json) include 230.40 CPU seconds for the 1,080 final lesson records, including 117.70 collecting and validating streams. The ridge fits cost 0.21 s. The seven fresh practice arms supplied 840 lessons. Screening and teaching each cost 7,372,800 nominal simulations across the eight fresh arms. Historical replay did no new search. The native pilot assessment took 16.03 CPU seconds. The two private and two fresh native assessments used 13.17, 27.41, 10.58 and 21.54 CPU seconds in order. The lesson receipts occupy 8,021,851 bytes. These component totals exclude previous research, discarded partial attempts, independent audits, orchestration and elapsed waiting. The simulations count requested budgets even when a state is easy. No lifetime efficiency claim follows.

**Next experiment.** Give two recipients the same proposed revisions. Randomly assign one a fixed private game budget and the other a second independent confirmation batch for close choices at the same total cost. Allow deferral, track acceptance and challenge earlier skills through autonomous continuations. Require both net gains over the untouched player and durable retention on new histories. Preserve observation occurrences with their generating policies so that evidence replay and regenerated experience remain separately testable.
