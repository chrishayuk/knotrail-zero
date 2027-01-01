# Replay guide

## Small verification

Use a disposable checkout at the research branch tip. Run from the repository root with Python 3.12, assertions enabled. The first three checks use the committed records. The notebook generator executes every cell. Open Judgement.html directly in a browser. The page works offline, displays recorded boards and computes the intervention summaries locally. It runs no training, search or live play.

~~~sh
set -e
p=search-study/xiii
(cd "$p" && shasum -a 256 --quiet -c SHA256SUMS)
python3 "$p/notebook13.py"
python3 "$p/demo13.py"
(cd "$p" && shasum -a 256 --quiet -c SHA256SUMS)
~~~

Optional browser test uses Playwright and an existing Chromium installation. Set CHROMIUM to its executable and run python3 search-study/xiii/browser13.py. Desktop 1440×900 and mobile 390×844 were exercised offline, with both games, every panel, quota controls, all nonempty outcome filters, navigation and reset.

For the independent Python confirmation replay install NumPy locally and run python3 search-study/xiii/replay13.py. This uses tracked data, the original text policy and definitions in the research tree. It needs no compiled engine. It reconstructs legal paths, template sums via literal masks, the features, tree votes, defender enumeration and paired play. All 16,384 ordinary roots and 2,048 disagreements matched for the incumbent and positive-mean judge, including their guarantee bits. All 8,192 paired score totals matched. Floating-point operations use the recorded order.

## Full native reproduction

Use the [XII prerequisites](../xii/REPRODUCE.md) through the X play build, then run python3 search-study/xii/build.py to prepare the two frozen XII tools. Keep all previous results. Python 3.12.2, NumPy 2.4.2, rustc 1.98.0, Clippy and macOS were used. Matching toolchains matter for byte comparisons. The private build merges the checked-in Rust judging functions into a copy of the XII experiment. It checks the expected source suffix and compiles both configurations under Clippy with warnings denied. No workspace changes or external services are needed.

~~~sh
set -e
p=search-study/xiii
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 RAYON_NUM_THREADS=1
mkdir -p work/xiii
for job in build13 learn13 test13 results13 audit13 confirm13 replay13 simplify13 demo13 notebook13
do
  nice -n 17 python3 "$p/$job.py"
done
(cd "$p" && shasum -a 256 --quiet -c SHA256SUMS)
~~~

By default test13 resumes from existing panels and series. In a separate disposable checkout, to force full regeneration before the loop, move the results directory to work/xiii/original and create an empty results directory. Afterward compare the records excluding *-cpu.json, which are machine-specific. The original timing receipts remain unchanged on in-place replay. Keep previous campaigns and the model source files in their original paths.

## Protocol and files

* The parent was 8ae74dc. Registration 180c5f6 and freeze 7a8c961 precede panels A and B. Follow-up registration 2ebad0e precedes confirmation 25cf79c. The simplified policies tested in whole games are exploratory. The breakpoint control in the initial ranking tables is also exploratory.
* The loader checks the previous teaching files against XII's hashes. For each of three training streams per game it uses 768 forced paired decisions, weighting the two policy continuation pairs together at 50% and four random continuation pairs together at 50%. Convert each outcome from −1/0/+1 to 0/½/1. Subtract incumbent from challenger. Fit 12 bootstrapped depth-three trees per stream (minimum 32 per leaf), same index draws across feature sets. Seeds are 174000 through 174002. A positive mean across the three fitted ensembles accepts, as does strict unanimous positive judgement in the selective arm. Strict unanimous negative rejects. All other selective outcomes abstain. No exact result enters these fits.
* Seeds for A/B are 170000000 + 100 × ASCII(game) + 10 × panel index + task index. Games o and c mean Othello and Connect Four. Tasks 0, 1 and 2 are ordinary roots, paired starts and disagreements. Confirmation seeds are 175000000–2. Sample one position per random legal game, with more than one legal move. Paired starts alternate depths 16/24 placements in Othello and 8/12 in Connect Four. Ordinary and disagreement roots have six empties. The latter require endpoint disagreement. Exclude previous XII sampled states and teaching visits, earlier fixture populations and other panels up to reflection for Connect Four or eight symmetries for Othello. Shared prefixes or future continuations can occur. No claims about disjoint complete game trees.
* In results, files ending in .gz are gzipped JSON. Prefixes o-0/o-1 and c-0/c-1 denote panels A/B. c-2 is confirmation. Input rows contain mine/theirs bitboards and a hexadecimal action history. Othello uses row-major 8×8 cells and pass 64. Connect Four uses zero-based columns and stride eight from the bottom. Output proof rows contain the optimal outcome then [move, exact first-move value, fixed-policy guaranteed win] for each policy in lock.json order. Games rows have one 0–4 total per policy per paired start. Trace rows contain features, moves, judge values and [move, incumbent score, challenger score, first group score] for each legal action. Empty features and values mean endpoint agreement. Values 5–8 are margin, group, expanded and transferred estimates. Index 9 is selective status. Values 10–21 are the three fits per family in the same order. At index 7 the sign is the executable decision rule.
* Inputs 0–7 cover placements, legal count, affected count, initial and final leader margins, implied switching fraction and both leaders' score increments. Inputs 8–14 relate the first score group and its complement to the two leading actions. The first group is the base scorer in Othello and the first half of the term-off dictionary in Connect Four. Inputs 15–21 add six fractions outranking each move on opposing or partial scores and normalised placement count. Inputs 22–37 are challenger minus incumbent counts of empty, own, opposing and out-of-board cells at axial and diagonal offsets of distance one then two. Acquisition learns thresholds on supplied observations. Interpolation controls can choose other actions. The two endpoint actions always remain available to the binary judge.
* Per-panel analysis files retain ranking permutations, every attainable-count oracle maximum, activations, displacements, abstentions, policy gains/losses and paired scores. confirmation.json summarises the larger exam. Its inputs and outputs permit identity-level reconstruction. exploratory.gz records whole-policy ablation pairs and changed IDs. Series files hold all prefixes, starting player then ten unconditional, ten positive-mean and ten unanimous policies. sequences.json stores first acquisitions, recoveries and losses by position index for each step. In this special experiment the group output is the original base scorer and the learned Othello judge stays frozen.
* Ranking intervals use 4,000 paired bootstrap samples of roots, reranking with replacement, fixed pseudorandom tie order and a recomputed equal-count uniform expectation in every draw. Other intervals are approximate paired 95% mean intervals with multiplier 1.9623. Scores use paired starts and net guarantee deltas use ordinary roots. Intervals condition on the fitted scorers. The initial criterion requires a positive lower ranking bound on both panels within a game. Secondary analyses have no multiple-testing correction. A point estimate below the observed regression cap does not bound future risk.
* Independent verification recomputed exact action outcomes on all 4,096 disagreement roots across five samples and 128 ordinary roots. The audit checked initial-panel tree outputs, the five frozen global policies against XII and all 11 unconditional prefixes for three histories against the earlier engine. The additional Python reconstruction covers the larger confirmation. The Rust wrappers use the original compiled scorers, with no new learning graph or production player.
* Logged successful computation segments total about 122.4 CPU seconds including fitting, generation, exams, confirmation, exploratory replay and independent checks. This excludes previous teaching, builds, some summary work, browser checks and backup. One low-priority CPU worker at a time, numerical thread limits, no GPU training. The local guard monitors memory pressure, CPU contention, QLM use, disk and process-group RSS. Its 5 GiB free-space and 1 GiB group limits apply to this machine. The research directory is about 7 MiB.

## Local recovery

The ignored Zero XIII bundle is incremental from **20ce6d6**, so it requires the full Zero XI bundle. It includes the intervening XII history. No separate XII bundle is necessary. Use absolute bundle paths and a new destination. Both bundle files are local to the same disk. The bundles cover committed source, evidence and tags. Rebuild ignored executables from source.

~~~sh
set -e
base=$PWD/work/xi/zero-xi.bundle
delta=$PWD/work/xiii/zero-xiii.bundle
(cd work/xi && shasum -a 256 -c zero-xi.bundle.sha256)
(cd work/xiii && shasum -a 256 -c zero-xiii.bundle.sha256)
git clone --bare --branch research/zero-xi-interference "$base" restored.git
git --git-dir=restored.git bundle verify "$delta"
ref=refs/heads/research/zero-xiii-judgement
git --git-dir=restored.git fetch "$delta" "$ref:$ref"
git --git-dir=restored.git fsck --full
git clone --branch research/zero-xiii-judgement restored.git restored
~~~
