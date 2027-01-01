# Replaying the authority experiment

Use a disposable checkout. Run from its root. All data and inference are local. No network or training service is needed. Keep the archived evidence. Python 3.12 and the standard library suffice for the notebook and static demonstration. The scripts generating them take seconds to run. The notebook builder also executes all its cells.

~~~sh
p=search-study/xii
(cd "$p" && shasum -a 256 --quiet -c SHA256SUMS)
python3 "$p/demo12.py"
python3 "$p/notebook12.py"
(cd "$p" && shasum -a 256 --quiet -c SHA256SUMS)
~~~

Open Authority.html directly from disk and move the shared slider. R resets. The separate choices button uses two manually chosen endpoints as a hindsight illustration. The slider recomputes first-move scores from genuine recorded evidence. Outcomes are fixed solver records. No model training or search runs in the browser. An optional Playwright test uses a local Chromium binary specified by CHROMIUM and browser12.py.

## Native rebuild

Follow the [XI prerequisites](../xi/reproduce.md) through the X build. Required local products are the VI exam executable, X play and X play-src. Use the pinned Rust toolchain with Clippy, Python and NumPy. No changes to the workspace manifest are required. build.py compiles the repository's existing game and policy modules locally into two tools. Othello imports the VI compiled policy reader and evaluator. Connect Four imports the original C4 policy, model and region code. For byte comparisons use the original platform's Python, NumPy, zlib and Rust versions. Keep Python assertions enabled.

~~~sh
set -e
p=search-study/xii
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 RAYON_NUM_THREADS=1
mkdir -p work/xii
for job in build xii fit12 qualify12 report12 retest12 diagnose12 audit12 ceiling12 demo12 notebook12
do
    nice -n 17 python3 "$p/$job.py"
done
(cd "$p" && shasum -a 256 --quiet -c SHA256SUMS)
~~~

The builder copies source into ignored work/xii. Start with that directory empty. The training samples, initial panels and ordinary exams are checkpointed by file. To regenerate those as well, **only in a disposable checkout**, move results to a sibling reference directory, make an empty results directory, then run the full sequence. Compare deterministic files against the reference, exempting *-cpu.json. Existing evidence writers refuse changes. With recorded outcomes present, report12.py, diagnose12.py, audit12.py and ceiling12.py recheck the records. The audit can also resume a long independent game replay from history N via audit12.endpoints(N). Reported times omit setup, failed attempts, UI, packaging and some audit work. Run one low-priority worker and pause if competing workloads need resources.

## Recorded evidence

* Protocols were committed before fits and before the second independent panel. results/lock.json lists SHA-256 digests of the six streams, learned trees and exported model files. The ordinary arms are off, full, quarter, half, threequarters, binary, continuous, competition and consequence. Twelve additional columns give individual fits by mechanism then stream. Only the nine main arms transfer to other Othello histories.
* Game labels o and c mean Othello and Connect Four. For C4 the filename suffix 11 simply denotes the primary fixture, seed 101. Training seeds use 140000000 + 100 × ASCII(game) + stream index 0–2. Test seeds use bases 150000000 and 160000000 with offsets 0 and 1 for roots and starts and 2 for first-panel disagreements. Input records begin with two relative bitboards and the move sequence in hex. 64 is an Othello pass. Disagreement rows append off/on choices, features and outcome pairs. Gzipped JSON uses deterministic timestamps.
* Training draws a random legal path up to one empty, samples without replacement among decisions from placement eight, and keeps the first unfamiliar disagreement, at most one per game. Two paired continuations use both agents off and both on. Four more use independent streams of matched random play. Label is the paired mean on-minus-off difference with win 1, draw ½, loss 0. Othello paths and roots are checked under eight symmetries, C4 under horizontal reflection. Training excludes every XI address panel root plus earlier XI test panels in Othello and both ROUTE root and disagreement files in C4. Each labelled rollout checks all visited states against the exclusions. Different games can share prefixes. Fresh roots exclude sampled decisions and all logged continuation states. We do not claim disjoint complete game trees.
* Inputs 0–7 are placements, legal count, number of affected candidates, off margin, full margin, ratio of off to total margin, and the score change for each of the two leaders. Inputs 8–14 are the two incumbent group margins, sum of absolute group margins, then both leaders' scores in group one and group two. Othello splits base from additive terms. C4 splits the frozen dictionary in half. Original endpoints preserve score summation and ties. Intermediate scores use affine interpolation between the recorded endpoint scores. The evaluator can bypass authority if endpoint leaders agree.
* A regression tree minimises within-leaf squared error. Depth is at most three, leaf minimum 32. Strictly positive mean enables the term for binary decisions, with majority of three independent fits. Continuous uses the average of (1 + leaf mean) / 2. None uses a solver, board coordinates, new spatial features or inference search. The pre-existing operators, score partitions, sampling strategy, continuations and tree learner were supplied. The authority models are private experimental wrappers around existing executable players.
* Each exam stores paired half-points in games (0–4 per opening) and [best attainable outcome, [move, exact value of move, guaranteed win bit], …] for each root. Ties use first legal move. Guarantee verification follows a fixed policy against every reply, stopping early at a counterexample. The independent exact search computes the outcome assuming perfect subsequent play by both sides. challenge rows are deliberately conditioned on disagreement and never pooled with ordinary tests.
* The historical study holds the latest term on or off on every turn of the tested player. For Othello, off is the pre-lesson incumbent. For C4 the historical joint player has 176 on, while the common opponent is the archived off player. Games use random legal starts after 16 or 24 placements in Othello and 8 or 12 in C4, alternating evenly, and both seat assignments. The scoring player may differ from the generated player. The results do not measure external playing strength.
* Summaries preserve gained, lost, rescued and sacrificed IDs. Net intervals use percentage points across ordinary roots. Game intervals use paired openings. Transfer intervals use 11 history means conditional on shared roots and three upstream families. All intervals are descriptive 95% paired Student intervals without multiplicity adjustment. The regression budget is applied to the observed loss count. It is not a confidence bound on population risk.

## Verification and operating limits

The archive replay matched both endpoints on all 8,192 XI Othello roots and both endpoints plus the contextual player on all 59 ROUTE roots. Audit checks independently reconstructed 10,752 model decisions on disagreement rows from logged scores, tested exact values on 96 roots per game, and checked the endpoint guarantees on all 4,096 first-panel Othello roots in all 12 histories. The existing X engine's paired-game traces were replayed using array-based rules, including starts where a prior pass changed the side to move. The independent action-envelope check solved all 512 disagreement positions again. The post hoc envelope and endpoint oracle are assessment only.

The first audit resumed after history 7 for the last four histories under disk pressure. Panel generation, learning, qualification and post hoc bounds logged approximately 54 CPU seconds across successful timed segments. This excludes independent replay and audit, builds, input exclusion setup, browser testing and backup. One low-priority CPU worker at a time, single-threaded numeric libraries and no GPU. The local supervisor yielded to QLM above four cores and paused under non-normal memory pressure or a 1 GiB group RSS limit. The free-space floor was 8 GiB for the main runs and 5 GiB for lightweight verification and recovery. The repository evidence occupies approximately 18 MiB. No deployment or change to upstream players was made.

The Zero XII recovery bundle is incremental relative to 20ce6d6. To restore outside the repository use absolute paths to the two ignored local bundles. Verify their adjacent SHA-256 files first. The original Zero XI backup contains the full history and both championship tags.

~~~sh
git clone --bare --branch research/zero-xi-interference /absolute/path/zero-xi.bundle restored.git
git --git-dir=restored.git bundle verify /absolute/path/zero-xii.bundle
git --git-dir=restored.git fetch /absolute/path/zero-xii.bundle refs/heads/research/zero-xii-authority:refs/heads/research/zero-xii-authority
git --git-dir=restored.git fsck --full
git clone --branch research/zero-xii-authority restored.git restored
~~~
