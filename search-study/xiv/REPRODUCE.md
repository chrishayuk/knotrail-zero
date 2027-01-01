# Reproduce Zero XIV locally

Use the root of a disposable checkout. Python 3.12.2, NumPy 2.4.2, rustc 1.98.0 with Clippy and the existing Connect Four files were used on macOS. No network, solver service, additional self-play, other project or external package for playing the game is needed. The lightweight notebook and HTML builders use only Python's standard library. Keep assertions enabled.

~~~sh
set -e
p=search-study/xiv
(cd "$p" && shasum -a 256 --quiet -c SHA256SUMS)
python3 "$p"/notebook14.py
python3 "$p"/demo14.py
(cd "$p" && shasum -a 256 --quiet -c SHA256SUMS)
~~~

Open Unseen.html directly from disk. To check keyboard and touch layouts in offline Chromium, run browser14.py with Playwright installed and CHROMIUM set to the browser executable. The notebook generator executes all cells, including independent reconstruction of the ranking and the quota exchange. It writes an unexecuted copy for interactive use.

## Full run

From the repository root, use one low-priority job at a time. The build assembles the existing XII generator, game, scorer, XIII features and judgement execution, replacing the fixed intervention with panel.rs. The binary and scratch files go into work/xiv. No Cargo or production sources are edited.

~~~sh
set -e
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 RAYON_NUM_THREADS=1
p=search-study/xiv
for job in build14 screen14 fit14 qualify14 results14 extra14 quota14 audit14 allocation14 notebook14 demo14
do
  nice -n 17 python3 "$p/$job.py"
done
(cd "$p" && shasum -a 256 --quiet -c SHA256SUMS)
~~~

Existing exams resume per block. For a fresh rebuild in a disposable copy move search-study/xiv/results aside before the loop, preserving every prior campaign. Compare regenerated files excluding the machine-specific CPU receipts. The Python audit reuses the earlier Python replay with a term-dependent scorer bound in memory. It uses original text templates and separate move generation, outcome verification and game replay. It does not rely on the compiled Rust scorer. Full game replay checks paired totals for the expanded judge. For every primary, restoration and secondary disagreement it checks all logged candidate scores, expanded features, four judge outputs and exact selected action outcomes. It also checks guarantees for the incumbent and expanded judge on ordinary roots and disagreements. The final two quota panels independently check estimates, moves against exact values, disjointness and counts without any additional whole-game assessment.

## Reading the evidence

* screen.json contains all displacement counts and selected term identities. Indices are zero-based in the relevant reference or early player file. The earlier dictionary is always the step-100 reference. The offer is either a single restored term or an appended later term. For the latter, the group split stays fixed at half of the original dictionary. Signature matching sorts predicates including masks and minimises over horizontal reflection. This excludes those syntactic duplicates, with no guarantee of semantic independence.
* The fresh screen seed is 180000000. For each teacher use 181000000 + 1000 × source history + source index. Sampling and the two policy and four random paired rollouts follow [XIII](../xiii/REPRODUCE.md). Each training file records all sampled actions, feature vectors, continuation outcomes and canonical visits. Split targets weight the two rollout families equally. No exact values enter training. Bootstrap tree seeds are 182000000 + source history. The full 38 inputs, first 22 and last 16 are matched by bootstrap draws and maximum depth three with minimum 32 rows per leaf. A positive mean of all three fits accepts, or all three must be positive for the stricter variant.
* lock.json records the policy column order and digests of training inputs and models. The XIII comparator reuses its frozen three expanded fits. It saw seed 101 during its previous learning. Only the later secondary test removes 101 entirely from the evaluation players. No target-specific terms appear as judge inputs. The job named ranks uses 22 inputs including scores, phase and ranks.
* Read .gz files as gzipped JSON. Qualification files use history, task, term index and panel number. Each includes the original relative bitboards and legal path in hex. Proof rows contain best attainable outcome, then [column, exact subsequent outcome, guarantee bit] per policy. Trace rows contain 38 inputs, chosen moves, judge estimates and individual [column, off, full, first-group] scores. Competition totals are in half points across two seat assignments, from 0 to 4. The comparison player always uses off.
* A/B seeds start at 183000000 plus 1000 × panel and ten times sorted fixture index. Task offsets 0, 1, 2 denote disagreement, ordinary and paired start. Use the same seed plus 10000000 for rank ties and bootstrap draws. The extra six terms use 185000000 plus ten times sorted index and task offset, with ranking seeds 186000000 plus index. For the allocation replication use 187000000 plus 100 × panel and sorted index, tie shuffle 188000000 plus panel, bootstrap 189000000 plus panel.
* All assessment starts and roots are unique up to reflection across terms and panels. Exclusions include the earlier XII and XIII sampled roots, XII teaching visits, ROUTE counterexamples, the unlabelled screen and current teaching visits. The policies themselves share a training system. Overlap of game prefixes, successor positions and unknown earlier experience is possible.
* Per-term detail files preserve change identities, paired score intervals and policy outcomes. summary.json is the original test, contrast.json includes the six-term comparison and pooled descriptive summaries. quotas.json and pooled.json are exploratory. allocation.json is the additional replication. Exact outcomes never select interventions. All incremental scripts are isolated from competitive players.
* Rankings compare the same number of proposals with expected uniform sampling without replacement, aggregating equally per term. Uncertainty is conditional on these fixed players and proposals. Use 4,000 paired bootstrap draws within term, repeating ordering in each draw. For the final allocation contrast use 2,000 draws stratified by term and recompute both allocation and ranking. Paired score and guarantee intervals use an approximate 1.965 standard errors over starts or roots. No multiplicity corrections. Neither resampling nor large game counts create extra independent training histories.

## Local recovery

The local Zero XIV bundle is incremental from 20ce6d6. It includes XII and XIII along this branch, and depends on the existing full XI bundle. Both files are ignored, on the same disk. The bundles protect committed evidence, sources and championship tags. They do not contain ignored working binaries or an off-device copy.

~~~sh
set -e
base=$PWD/work/xi/zero-xi.bundle
delta=$PWD/work/xiv/zero-xiv.bundle
(cd work/xi && shasum -a 256 -c zero-xi.bundle.sha256)
(cd work/xiv && shasum -a 256 -c zero-xiv.bundle.sha256)
git clone --bare --branch research/zero-xi-interference "$base" restored.git
git --git-dir=restored.git bundle verify "$delta"
ref=refs/heads/research/zero-xiv-unseen-judgement
git --git-dir=restored.git fetch "$delta" "$ref:$ref"
git --git-dir=restored.git fsck --full
git clone --branch research/zero-xiv-unseen-judgement restored.git restored
~~~
