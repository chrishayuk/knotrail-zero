# Reviewing the DEPTH experiment

Run commands at the root of a dedicated Zero checkout. Preserve the frozen results in the original worktree. Use Python 3.12 with assertions enabled. The interactive HTML is self-contained. Open Board152.html, use the arrows for the reveal, choose any legal white response, and press R to reset. The highlighted reply minimises the final margin against the frozen policy. A pass is a move. Change the fit or teacher to reset the board at the same root.

## Evidence only

The notebook HowFarBack.ipynb works from this directory or the repository root. Its analysis cells use the standard library. The following rebuilds the summaries from game records and checks them against the saved results. The check script adds Rust replay without neural weights or the Learn snapshot.

```sh
d=foundation/depth
mkdir -p work/depth
python3 "$d/report.py" o
python3 "$d/report.py" c
python3 "$d/review.py"
python3 "$d/check.py" o c t
```

Each gzip file contains JSON. The o and c prefixes identify games. t indicates the second Othello cohort. Each stage saves root paths as hex bytes, in ascending legal action order for the corresponding label arrays. Pass is byte 40 in hex. Trial scores are signed changes in wins minus losses, twice the score-point change. The first 256 positions fit the layer, the next 96 screen it. The two wide bands use 96 and 48 instead. The priced variant uses the recorded permutation to add 154 training and 57 private roots. The issued grants and cold views are in *-history.gz. The frozen bank holds the actual coefficient arrays and trial ledger.

For o and c panels, the JSON alias file maps history and arm to the shared trajectory index. Game data are indexed by seat then trajectory. Each entry stores the post-opening hex path and the score sign for the player evaluated. For endgames, each entry holds only the policy's own actions in depth-first order with a shortcut on first refutation, and a 0/1 verdict. Read the binary summary's three counts as verified, refuted and unused for these panels. A refuted win may be a draw. Transfer panels use per-history named paths directly. Counts across openings and histories include aliases. Never treat these rows as independent games.

The [independent Othello rules](../novel/independent.rs) use ray scanning. The Connect Four verification executables use the repository rules with independent traversal. Checks cover 934,870 continuation records, 128,260 complete game records and 17,536 proof streams, including repeated paths. Replay verifies legality, terminal score and reply coverage for the actions supplied. It does not attribute actions to their models. Separate standalone execution checked 1,000,057 Othello and 221,717 Connect Four decisions, including all sampled candidate turns for 6, 16 and full in the main games, proof first moves and both players in the fresh direct challenge. Checks deduplicate paths within a model and panel.

## Native laboratory players

The run used macOS arm64, rustc, cached locked dependencies, NumPy and the external alpha source pinned in [the alpha setup](../alpha/README.md). The native Connect Four crate uses the existing Cup manifest and its frozen dependencies. The learning ledger runs in the separate Learn alpha workspace. Set LEARN_ALPHA as specified there. Keep third-party inputs out of Git.

```sh
export CARGO_BUILD_JOBS=1 RAYON_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
d=foundation/depth
bash foundation/alpha/build.sh
python3 foundation/novel/build.py
python3 "$d/build.py"
python3 "$d/parity.py" o
python3 "$d/freeze.py" o
python3 "$d/freeze.py" c
python3 "$d/attribution.py" o
python3 "$d/attribution.py" c
python3 "$d/frontier.py" o
python3 "$d/demo.py" o
```

The freeze script reopens the saved evidence in scratch databases, compares both views and writes text models into work/depth. The CLI reads one legal hex path per line and prints the next action as a decimal index, 64 for pass or 65 at terminal. Type a blank line for the starting board. Use only local trusted models. A coefficient file is a snapshot. It will not follow future withdrawals without re-export.

```sh
echo 2c1d121a130a1e3509082b113e1f0032142d160e36150c25103d3433262f063b020d3f032a2e392704370f312229380b21181901 | work/depth/o-player work/depth/o0-16.txt
printf '\n' | work/depth/c-player work/depth/c0-16.txt
```

The example command loads a first-cohort fit. The demonstration uses the other six fits in t-freeze.gz. For Connect Four source parity build the original examples/challenge and cup-c4 binaries per [Cup](../cup/REPRODUCE.md), then run python3 foundation/depth/check_sources.py c. The recorded comparisons match on 874 positions per source. NOVEL prefix reconstruction covered all 18 additive fits, 22,958 proof decisions and 12,288 complete games.

## Full acquisition and evaluation

In a disposable checkout run the native setup first. Existing stage files permit resuming without rerunning teaching. The --check flag forces recomputation and exact comparison. Timing logs are appended in ignored work/depth. Archive the logs separately per run. Original timing receipts remain immutable. The original paired opening and root manifests remain fixed for exact replay.

```sh
for g in o c
do
    python3 "$d/train_bands.py" "$g" --check
    python3 "$d/freeze.py" "$g"
done
python3 "$d/transfer.py" o --check
python3 "$d/transfer.py" o --test
```

To regenerate championship-style comparisons, set aside the result chunks in a disposable clone. Leave the manifests, frozen models and alias maps in place. The initial run generated manifests before matching. Later runs read the JSON in sorted key order, so external opponent order may differ. Edax exact paths can depend on its native build. For the external assessments prepare work/othello/zero-othello as in [NOVEL](../novel/native.sha256), CPU PyTorch and the three files under work/depth/rivals listed in [external.sha256](results/external.sha256), following [Cup](../cup/REPRODUCE.md). Use a fresh Edax directory without a book. Omit the external command to use only internal opponents.

```sh
mkdir -p work/depth/original
for g in o c
do
    for k in home six absolute repeat
    do
        mv "$d"/results/"$g"-"$k"-*.gz work/depth/original/
    done
done
for k in eight uct edax azg
do
    mv "$d"/results/o-"$k"-*.gz work/depth/original/
done
for g in o c
do
    python3 "$d/exam.py" "$g"
    python3 "$d/exam.py" "$g" --repeat
done
python3 "$d/exam.py" o --external
git diff --exit-code -- foundation/depth/results
```

Use one heavy worker. The acquisition and evaluation scripts check for work/depth/STOP at batch boundaries and pause under load. Resume after clearing a requested stop. Exact replay depends on the original floating point stack. The portable summaries and independent scanner do not require retraining or access to private research archives.

The two example responses were 23 (H3) and 3 (the fourth column). The offline browser rehearsal used Playwright with installed Chrome at 1440×900 and 390×844. Run python3 foundation/depth/browser.py to repeat it. The script exercises the manual reveal, reply, back, worst-case finish, policy change and reset. The notebook ran in a local Jupyter kernel. Its outputs are cleared for review.

Use python3 foundation/depth/timing.py to compare the recorded arm costs. The current transfer --check path clears both adapter and regression caches. It compares regenerated content with the frozen files and appends new timing rows to work/depth/t-cold.jsonl. Read only a single complete execution at a time.
