# Reproduce Zero VI

Run commands with Bash from the root of the recovered Zero repository. The claims in [the report](README.md) are local research findings, and these files include unpublished material. No network service, opening reserve, website, external engine or solver training input is needed. The learner is built separately from the examiner. Use the pinned repository versions of the supporting IV/V code.

## Start in minutes

Open [pair.html](pair.html) or [branch.html](branch.html) directly from disk. The displays replay actual positions, branch outcomes and interventions. No live fitting occurs in HTML. Try the three notebooks in a fresh Python kernel from this directory or the repository root. They are [One edge](One-edge.ipynb), [Earlier learning](Earlier-learning.ipynb) and [Eight boards](Eight-boards.ipynb).

The following run the file and lineage audit, execute all notebook cells using Python, and compare both HTML files to reconstructed evidence. Use Python 3.12 as tested, with assertions enabled. No Jupyter server is necessary.

```sh
(cd search-study/vi && shasum -a 256 --check --quiet SHA256SUMS)
python3 search-study/vi/verify_records.py
python3 search-study/vi/notebook.py
python3 search-study/vi/trace_pair.py
python3 search-study/vi/exhibit.py
python3 search-study/vi/curve.py
```

The first two paired competitive estimates are 8.973524 and 10.590278 points. The last notebook checks the 15,336 millionths contrast and the zero contrast of every previous column. With NumPy installed, check the entire certificate set with `python3 search-study/vi/witness_check.py`. Do not pass `scan` for this short check.

## Reopen actual graphs

Use a clean disposable checkout with Cargo and Rust 1.98.0 including Clippy, Python 3.12 and NumPy 2.4.2. Avoid multiple Knotrail builds in the same release directory. The adapters expect exactly one locked Knotrail rlib. The offline flag assumes Cargo has the pinned sources cached. For full timing comparability use macOS, where resource usage reports peak RSS in bytes. Run serially. The existing Mac wrapper `python3 search-study/acquire/light.py COMMAND ...` runs one low-priority group and pauses under pressure. The following are individual commands so you can stop between stages.

```sh
nice -n 17 cargo build --release --lib --locked --offline -j 1
nice -n 17 python3 search-study/vi/prepare.py
nice -n 17 python3 search-study/vi/ablate.py
nice -n 17 python3 search-study/vi/confirm.py restore
nice -n 17 python3 search-study/vi/probe_pair.py check
nice -n 17 python3 search-study/vi/qualify_offline.py reopen
```

The trainer never receives a test outcome. Each ordinary step starts with the executable and a single repository. The example entry files are gzip-compressed native databases. The restore commands check both the cut and retained link against independently stored proposals and score vectors. The continuation example includes the private opponent. Rejection of all ten offers is expected for H.

To rebuild from **recorded observations** including the source fit, instead of starting at an intermediate graph, run the following after preparation.

```sh
nice -n 17 python3 search-study/vi/reconstruct.py 0 18
# Optional full 36-history replay
nice -n 17 python3 search-study/vi/reconstruct.py all
```

This re-creates canonical splits from the archived teaching streams. It checks SHA-256 of graph inputs, each source and target revision, the private trials and selected clauses. Then it replays both interventions against native and compiled execution, and plays both frozen players anew against UCT with the recorded seeds. Expect 512 identical complete game paths per history. A check fails on a changed path, coefficient, pin, score, mask, or trial. Floating-point optimisation and ABI differences on other toolchains may affect identity. The current implementation reconstructs the source exactly before reading its now verified transcript to populate the downstream directory.

## Reading the records

* `results/` is the first 12-history comparison. `confirm/` contains the 36 new competitive panels. Each `freeze.json` commits to the trial set. The first protocol, first lock, first results, new protocol and new lock were committed in that order at 391f7c5, c6a333a, 6860b6c, be147b9 and 89cd7f8.
* `trajectory.csv` rows describe entry and every attempted cycle. Blank game results mean unplayed. `proof-k.gz` is gzip JSON. Its rows pair a flat sequence of legal move and optimal outcome with one move and worst-case continuation outcome per player in the named order. A capability is identified by panel, root index and side to act. Each observed transition from non-win to win is a first acquisition unless the same root was won before. Entry wins are already historical.
* `run-k-ARM-32.json.gz` or `confirm/hk-ARM.gz` are ordered snapshots. Each term stores node ID, two probe IDs, zero-based gate index (−1 when absent), parent ID (0 when absent), and integer coefficient in millionths. The activation is the bit count of common orientations, zeroed if the optional earlier activation is absent. Gate activation is independent of its score weight. Selection 99 is a hold. Trial indices 0, 1 and 2 denote multipliers 1, 0.5 and 1.5.
* `games-k.gz` stores hex-encoded suffixes following the recorded root, one byte per action in row order with 64 for pass. The first study uses `opening.json.gz`, the following studies `o-k.gz`. The single-address and screening tests reuse confirmation roots. Each paired opening alternates the player's seat. Margins are from the tested player's perspective. Replays of the same panel must not be counted as new evidence.
* `ledger.csv`, `costs.json.gz`, assessment cost files and `trends.json.gz` retain timing, failed attempts and crossings. `continuation/`, `payback/`, `prefix/`, `single/`, `bridge/` and `screen/` are separate interventions. `certificates.json.gz`, `expanded.json.gz` and `causal.json.gz` retain legal prefixes, dependency ancestry, and exact per-root edits. Repeated certificates from nested tests do not count as independent fits.

## Optional full regeneration

Use a **second disposable clone** with an empty work directory. Preserve the original recorded results by moving the copy aside in that clone. Run `cargo build` and `prepare.py` as above, then execute the following in order in that disposable clone. Do not run this long workflow on the working research branch. The steps are individually restartable where per-job files exist. If a teaching job is interrupted, first check for a partial file. The harness refuses to silently replace frozen records. The fresh clocks, compressed database bytes and timing-derived columns can differ. Compare histories only by their actual paired IDs and compare deterministic pins, decisions, projections, scores and game paths separately from time.

```sh
set -e
v=search-study/vi
mv "$v/results" work/vi/reference-results
mkdir "$v/results"
study() {
    local script=$1
    shift
    nice -n 17 python3 "$v/$script.py" "$@"
}
study streams
study data
study run donors full cuts
study freeze
study examine pops pred proof games
study restore all
study ablate all
study replay
study analyse
study fresh_streams build past later
study follow past prior
study library
study follow later fit freeze
study confirm pops exam validate cut restore
study paths all
study outcomes
study ledger
study trends
study qualify_offline all
study qualify_offline reopen
study test_gate exam
study economy build generate split fit
study charge exam
study probe_pair probe check games
study prefix fit restore
study prefix_eval exam
study witness_check scan
study depth_check
study causal
study bridge fit exam report
study screen fit exam report
study verify_records
```

Only the stream generation stages require teaching. The `prefix`, `bridge` and `screen` experiments read existing experience. Solver examination is post-freeze. Public distribution, current source execution on other architectures, GPU acceleration and release packaging are outside this study.

## Recovery

The final Git bundle includes the dedicated branch, the integration baseline and both championship tags with their reachable objects. Check the adjacent SHA-256 file from its directory, use `git bundle verify` inside a repository, then `git clone -b research/zero-vi-cumulative /path/to/zero-vi.bundle recovered`. In that clone run `git fsck --full --no-dangling` and the short checks above. It includes compact records and representative restartable databases. Ignored working databases, transient binaries, environment dependencies, unrelated refs, other repositories and uncommitted files are outside this recovery set. The backup is local to the same disk.
