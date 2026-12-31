# Reproduction

## Check the committed evidence

Run `bash foundation/gap/verify.sh` from the checkout with Python 3.12 and rustc. It requires neither the private Learn dependency nor any engines. It rebuilds the independent Rust grid verifier, checks paired estimates, recorded outcomes, opening separation, nomination, pinned implementation hashes, solver-derived action counts, trace arithmetic and isolated decision totals. It executes the code cells of [Gap.ipynb](Gap.ipynb) and checks the offline [inspector](Tree.html) against its source. This verifies archived evidence. Live inference and independent labelling require the inputs below.

Optional UI checks use `python3 foundation/gap/viewer.py browser` with Chrome and Python Playwright. The inspector uses columns 1–7. Game strings on disk and runtime inputs use 0–6.

## Play the extracted graph

The local, untracked work/gap/graphs.zip contains seven Core databases, expected pins, the generic Python adapter and local macOS binaries. Its recorded SHA-256 is bf8c5642f94b317f5f2fb4c44db8b644840f8686ce8420c32c0586342e5e56eb. Check the archive against graphs.sha256 before extracting into a fresh directory. From there run

```sh
chmod +x target/release/zero-gap target/release/inspect
pin=$(python3 -c 'import json;print(json.load(open("pins.json"))["museum"])')
printf '204453\n' | python3 -I runtime.py work/gap/museum "$pin"
target/release/inspect work/gap/museum "$pin" 1617 1623
```

Expect zero-based 3 for the original. Substitute player0 for museum in both the pin lookup and runtime path to use the designated nominee. The archive is independent of the working directory after extraction. Use trusted local data and binaries. The original model blocks, training text and championship files are unnecessary at inference.

## Recreate training and the screen

Use a disposable checkout with an empty work/gap. Use the [Direct prerequisites](../direct/RUN.md) including the [RC2 setup](../rc2/RUN.md), Python with NumPy, Apple clang and libc++, Rust and cached dependencies. Set LEARN_ALPHA to the local pinned Learn v0.2.0-alpha.1 crate, RC2_ARENA to the native lab with the [exact opponent and weights](../native-clock/inputs.sha256), and DIRECT_BOOK to the local Pons book for diagnostic relabelling. The Git archive excludes those external dependencies. Retain the frozen inputs in foundation/direct/results.

```sh
set -eu
e=foundation/gap
bash foundation/alpha/build.sh
bash foundation/direct/build.sh
bash "$e/build.sh"
python3 "$e/build.py"
bash "$e/teach.sh"
bash "$e/grow.sh"
python3 "$e/trial.py" c
python3 "$e/install.py" c
python3 "$e/migrate.py" c
python3 "$e/trace.py" c
python3 "$e/nominate.py" c
python3 "$e/qualify.py" c hold 998500
python3 "$e/qualify.py" c screen 998701
python3 "$e/score.py" c
python3 "$e/package.py" c
python3 "$e/cost.py"
bash "$e/verify.sh"
```

These commands reconstruct the registered internal panel and failed screen only. The output writers compare deterministic evidence with tracked files. For independent Pons queries use a separate disposable reconstruction with results/positions.gz initially absent. Otherwise score.py reads the frozen labels. Source and data hashes matter for pin parity. Training and timing logs vary with hardware. In results/process.cost the four-field teacher rows report cumulative time through each fold, so count only fold one for totals. Student rows report one fit each. The warm timing includes IPC and excludes cold start. Aggregate CPU timing includes startup and shutdown.

[acquisition and graph import](install.py) · [Core traversal](src/main.rs) · [fallback](src/old.rs) · [cold runtime](runtime.py) · [private edits](migrate.py) · [evaluation](qualify.py)
