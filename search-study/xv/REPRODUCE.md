# Reproduce Zero XV

Use a disposable checkout of this research branch. Run the commands from the repository root with Python assertions enabled. The two demonstrations need only the tracked XV directory, a browser and Python 3.12.

## Lightweight check

~~~sh
set -eu
p=search-study/xv
(cd "$p" && shasum -a 256 --quiet -c SHA256SUMS)
python3 "$p/notebook15.py"
python3 "$p/demo15.py"
(cd "$p" && shasum -a 256 --quiet -c SHA256SUMS)
~~~

Open [Calibration.html](Calibration.html) locally. Switch between A and B. With 32 teaching positions per term the six addition quotas should sum to 192 in each stream. Compare the original allocation (−32, −43 points) with the calibrated one (+32, +40), then change the teaching dose or the family. The explorer replays recorded data. To exercise it in offline Chromium, install Python Playwright separately and run browser15.py with CHROMIUM set to the browser executable. The checked viewports were 1440×900 and 390×844.

The [notebook](Calibration.ipynb) reconstructs the intervention using paired continuations, scores and the recorded tie order. The builder executes the cells and saves an unexecuted notebook. Recompute the hindsight limit only after fixing the decision rule.

## Native replay

The original run used macOS, Python 3.12.2, NumPy 2.4.2 and rustc 1.98.0 with Clippy. Keep earlier results intact. Prepare the [native prerequisites through X](../xi/reproduce.md), including work/x/play-src. Use the same pinned dependencies as the earlier work. No championship or previous teaching run needs to be repeated. The harness copies modules into ignored build directories. Use one low-priority job at a time and pause for competing work.

~~~sh
set -eu
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 RAYON_NUM_THREADS=1
p=search-study/xv
mkdir -p work/xii work/xiii work/xiv work/xv
nice -n 17 python3 search-study/xii/build.py
nice -n 17 python3 search-study/xiii/build13.py
nice -n 17 python3 search-study/xiv/build14.py
for job in build15 evidence15 fit15 exam15 measure15
do
  nice -n 17 python3 "$p/$job.py"
done
nice -n 17 env PYTHONPATH="$p" python3 -c 'from build15 import build; build("c",live=True)'
for job in live15 conflict15 sensitivity15 audit15 sign15 ties15 notebook15 demo15
do
  nice -n 17 python3 "$p/$job.py"
done
(cd "$p" && shasum -a 256 --quiet -c SHA256SUMS)
~~~

Existing blocks resume. To regenerate them in a disposable checkout, first move just search-study/xv/results to a separate empty comparison location. For this mode replace the last checksum command with the following one. Timings depend on the machine and compressed bytes may depend on the exact toolchain.

~~~sh
(cd "$p" && grep -v -- '-cpu.json$' SHA256SUMS | shasum -a 256 --quiet -c -)
~~~

## Record structure

* Read results/*.gz as gzip-compressed JSON. Stream indices 0 and 1 correspond to A and B. The two Connect Four histories are 102 and 103. The Othello screen exception is in [screen.md](screen.md).
* offers.json fixes the order and identity of interventions. The teach files store the source observations and autonomous continuation results. Each six-empty position contributes six pairs, so the maximum pool across 17 terms and two streams totals 2,176 positions and 26,112 continuations. Smaller samples take prefixes. The 500 permutations in sensitivity.json reuse these pools. The primary bootstrap in measure15.py resamples teaching and exam positions within each term.
* teach-lock.json and freeze.json bind the teaching, fitted judges and offsets before assessment. The original registration is commit 045c4e0, the frozen fits are in 8239566 and the separate live registration is in 9e0bebb. Read matched.gz for the matched training controls and metrics.gz for the fixed-budget and threshold contrasts. In offsets.json, success is centred at 0.5. Add 0.5 to recover the raw challenger score. Subtract gain from that raw score to recover the incumbent score.
* The exam files contain disagreement positions, computation traces and proof outcomes. The roots and games files give the ordinary endgame and paired opening inputs. In live files, the policy columns are off, xiv, xiii, gain, success, safe, one, two, calibrated. Each roots entry records decisions, guarantee flags and proposal counts. Each games entry records paired totals in half-points from 0 to 4 and activity counts. Multiply the paired mean by 25 to get a percentage. policies.gz includes the sequence of new, recovered and lost root IDs. follow.gz covers the additional conflict and live panels. Live intervals use the sample mean ± 1.962 standard errors with one paired start or one root as the sampling unit. They condition on the fitted models.
* The last conflict sample reached 510 of 512 roots at the initial ten-million-attempt cap. We increased that cap to fourteen million on the same seed with unchanged eligibility. The earlier blocked positions remain excluded. Neither attempts nor the 500 reorderings are independent histories.

## Verification and cost

The Python checks in audit15.py use separate game logic to verify exact action outcomes for all 6,528 disagreements, including Othello, and selected outcomes on 2,048 further Connect Four conflicts. They reconstruct all nine policy decisions at 65,536 ordinary roots. They also check 67,584 policy-root guarantees and 12,032 policy-paired totals, including every incumbent and XIII guarantee and every XIII paired result in the history 103 follow-up. Other live cells are sampled. These are checks of the recorded experiments. The two evidence streams reuse the same computational histories.

Recorded stage receipts total about 188.7 CPU seconds after excluding nested roots and games receipts ending in -confirm-cpu.json already timed by follow. This excludes earlier learning, setup, separate builds, exclusion preparation outside timed blocks, failed attempts, browser checks and demonstration generation. It is a partial cost measurement. No production player or previously frozen judge was updated.

The local incremental bundle requires the verified XI bundle at 20ce6d6. Verify both sidecar checksums, clone the XI bundle bare, verify the XV bundle inside that clone, then fetch refs/heads/research/zero-xv-calibration from it. Compare the resulting tip and both championship tags, run git fsck --full, extract the XV directory from the recovered branch and repeat the lightweight check. External dependencies and ignored builds are outside the bundles. Copies on one disk cannot protect against disk failure.
