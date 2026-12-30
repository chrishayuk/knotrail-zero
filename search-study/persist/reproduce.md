# Replaying PERSIST locally

Use the repository root and the original files at 5565937 plus this
study. Tested with Python 3.12.2, NumPy 2.4.2 and Rust 1.98.0 on macOS.
Keep assertions on. The [guard](../iii/guard.py) runs the worker at nice
17 with single-thread limits and pauses it for host pressure. Use the
commands sequentially. The guard requires macOS process and pressure
read access. The research uses CPU only. No network, neural weights,
external ARENA or reserved confirmation starts are needed.

## Audit archived evidence

```sh
s=search-study/persist
guard=search-study/iii/guard.py
(cd "$s" && shasum -a 256 -c SHA256SUMS)
shasum -a 256 -c "$s/results/frozen.sha256"
shasum -a 256 -c "$s/results/impact.sha256"
for step in check qualify impact assess schedule certify transfer wider trace exposure
do
    python3 "$guard" python3 "$s/$step.py" || exit 1
done
```

These commands read existing transcripts, compare generated outputs and
require no new matches. The independent tree traversal checks every path
from the sampled four-empty boards including passes. The grid player
replays full recorded match legality and final scores. The additional
interpreter in exposure.py directly checks non-forced moves by the new
player. A match record contains panel ID, arm, colour, twice the points
and the full path as hexadecimal bytes, with 40 representing pass.
The larger-board paths are JSON row-major integers, zero-based with −1
representing pass. Bit sets use the least significant bit for A1.

Open [trace.html](trace.html) directly from disk. Its data are embedded.
The optional browser check uses Playwright with Chrome or Chromium in
CPU-only headless mode. It writes screenshots under work/persist.

```sh
mkdir -p work/persist
python3 "$guard" python3 "$s/browser_test.py"
ruff check "$s"
ruff format --check "$s"
rustfmt --edition 2021 --check "$s/witness.rs"
```

## Refit and regenerate

Use a separate throwaway checkout to regenerate all results. Put the
copy of search-study/persist/results aside and create an empty directory
at that path. Also put the copy of trace.html aside. Keep the previous
[Zero IV results](../iv/results) intact. The earlier port generator
checks the frozen Championship II sources. The driver makes all temporary
Rust source and binaries in work/persist and work/iv. Keep the two
championship tags available. Saved evidence files are compared when
present. Match transcripts are cached, so an empty directory is required
to replay the full tournament from scratch.

```sh
set -e
s=search-study/persist
guard=search-study/iii/guard.py
mkdir -p work/iv work/persist "$s/results"
python3 "$guard" rustc --edition=2021 -C codegen-units=1 -O search-study/iii/othello.rs -o work/iv/rules
study_step() {
    python3 "$guard" python3 "$s/$1.py" "${@:2}"
}
study_step games
study_step transfer
study_step qualify run
study_step mine run
shasum -a 256 "$s"/results/learner-*.json > "$s/results/frozen.sha256"
study_step assess run
study_step schedule
study_step certify
study_step wider
study_step depth
study_step trace
study_step impact fit
study_step impact run
study_step exposure
study_step seven
study_step variants
study_step check
```

Use Bash for the preceding function. The Rust adjustment fit also
regenerates the earlier convergence weights and checks their equality
before any new match. Thirteen thousand eight hundred and twenty-four
new matches are played by the two match studies together. To check the
assembled Rust driver after fitting, the unchanged adapter has one legacy
lint for isolating a bit. Keep the existing implementation frozen.

```sh
python3 "$guard" clippy-driver --edition 2021 --emit=metadata -Dwarnings -A clippy::manual_isolate_lowest_one work/persist/impact/main.rs -o work/persist/check.rmeta
```

Use the same runtime for byte comparisons. Gzip encoders and floating
point libraries can differ across platforms. The preview is a desktop
screenshot, outside the numerical experiment.

## Separation and interpretation

* The training scripts read random gameplay only for persistence. Exact
  tree labels and the sufficient-condition checker are external audits.
  The separate play adjustments learn only from the same rollout targets
  used previously. No assessor feeds a correction back to a policy.
* The original comparison and the extra programme use different fresh
  starts. The extra fit uses the original lessons to isolate the change
  in representation. Differences across the two panels are unpaired.
* The uncontrolled four-site feedback failure and the false predictions
  under literal transfer are preserved. The support relaxation in the
  alignment study followed inspection of the strict result. The final
  constant-displacement generator excludes boundary wrap. An initial
  development version with row wrap was discarded and rerun before the
  follow-up checks. The fixed-template control uses one additional slot
  in a scratch copy of the original enumerator.
* The external proof is only about positive persistence in the stated
  rules and geometries. Unmarked discs can also be permanent. No claim
  about perfect play, human competition or indefinite acquisition follows.
