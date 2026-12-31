# Frozen Foundation 2 qualification

[Findings](QUALIFICATION.md) · [Panel tables](TABLES.md) ·
[Executable notebook](Qualification.ipynb) · [Offline replay](Agreement.html)

### Verify the completed campaign

Run at the Foundation worktree root with standard Python 3.12 and rustc.
No training, external engine installation or network access is needed
to check the tracked evidence. The notebook uses only Python. The
verification program compiles separate game checkers in a temporary
directory and verifies the archived legal policy streams, outcomes,
independent Othello minimax cross-check, fit hashes, recorded teaching
blocks, alarm decisions, aggregate summaries and paired terminal games.
This is a receipt audit. It does not regenerate rival decisions or
independently establish that every move was made by the named binary.

```sh
python3 foundation/night/verify.py
python3 foundation/night/tables.py | diff - foundation/night/TABLES.md
python3 foundation/night/resume.py --test
```

In results, exports.gz contains every export and trial, lessons.zip
contains the original compressed teaching blocks with byte-level hashes,
and c0/c1/o0/o1.gz hold per-panel identities, response streams, probes,
interventions, matched controls and whole games. summary.gz is the
machine-readable appendix. No neural checkpoint or working database is
required. Match scores are percentages. A positive outcome is a player win.

### Local qualification only

Keep the original date-limited launcher retired. The separate supervisor
requires the original local native builds, the sealed exports and 288
blocks, panel files and prior helper. Run only on the designated machine
from this worktree. The commands below are the qualification path. There
is no call to training. If the panel files are absent, restore the roots
from the tracked panel archives or regenerate with qualification.prepare
after verifying all historical exclusion inputs. Never redraw after
looking at outcomes.

```sh
python3 -u foundation/night/resume.py >>work/night/resume.log 2>&1
python3 foundation/night/screen.py
python3 foundation/night/diagnose.py
rustc -O --edition=2021 foundation/night/optimal.rs -o work/night/optimal-c
rustc -O --edition=2021 --cfg disc foundation/night/optimal.rs -o work/night/optimal-o
python3 foundation/night/avoidable.py
python3 foundation/night/example.py
python3 foundation/night/archive.py
```

The local supervisor uses the existing process lock and pressure guard.
It runs one low-priority child group at a time for at most six hours per
invocation. STOP in work/night requests a clean stop. Inspect resume.log,
resume-events.jsonl and resources.log there. Failed workers get at most
two retries. Each completed task has a hash receipt in resume-state.json.
Restart the same command to recheck completed tasks and pick up missing
ones. Invalid completed hashes fail closed. Recover corrupt files from
a verified copy before resuming. Partial stage games are replayed for
legality and terminal value, proof streams are checked with Rust. Atomic
writes preserve earlier blocks. The disposable test kills a child during
a second block, verifies reuse of its first block, then checks rejection
of corruption. It does not signal the real workers.

### Historical overnight instructions (superseded)


[Protocol](PROTOCOL.md) · [Acquisition controls](PRIORITIES.md) ·
[Executable refutation notebook](Refutation.ipynb) ·
[Existing offline board replay](../coexist/Coexistence.html)

Run from the foundation/learn worktree root. The scratch prerequisites
are the [Foundation 2](../two/README.md) builds including world and proof,
the [priority helper](../coexist/fit.py) and the earlier archived panels.
Do not run a second copy. Use the current date and absolute deadline in
the protocol. The guard refuses new research stages after cutoff.

- Inspect work/night/log and work/night/resources.log. Resource columns
  are UTC, group, memory pressure, available GiB, external CPU percent,
  named project CPU percent, resident MiB, optional macOS speed limit,
  one-minute load and decision. Early rows predate the load column.
  Named projects may run under generic interpreters, so global load and
  total CPU are additional checks. No direct temperature sensor assumed.
- Inspect the current transient job with
  `launchctl print gui/$(id -u)/org.knotrail.zero.consolidate.20261231`.
  No login install, restart or KeepAlive. A lock excludes simultaneous
  research jobs. STOP under work/night requests a stop. The championship
  has its own unrelated guard and directory. Do not signal it.
- If restarting after a diagnosed failure only, inspect the log and
  ensure that the research job exited, unload its transient label with
  `launchctl bootout gui/$(id -u)/org.knotrail.zero.consolidate.20261231`
  and rerun `bash foundation/night/start.sh evidence learners qualification priorities`.
  Generation is deterministic per block, checkpoints use atomic rename,
  existing receipts must agree. Resume in the original order. A partly
  written stage can be regenerated. Preserve already frozen fits.
- Use `python3 foundation/night/check.py` for historical preflight and
  `python3 foundation/night/clock_audit.py` for an independent snapshot of
  complete championship pairs without premature ranking. Read the
  clock ladder from work/long/results.json only once complete.
- Scratch blocks c0-00.gz through o5-23.gz hold training and qualification.
  Each fit has a private Core state and JSON export. sealed.json binds
  48 exports before assessment. Per-panel outcomes.gz contains exact
  identity trajectories with retained, acquired, recovered and lost wins.
  Proof archives contain minimal ordered reply streams. Match receipts
  preserve both colours. Native ARENA is external to learning.
- Keep a compact reproducible selection of inputs, freezes and outcomes
  under foundation/night/results after auditing. Exclude working databases,
  native binaries, third-party assets and local paths. Run
  `bash foundation/night/backup.sh` after milestone commits. Each bundle
  includes the research branch and both historical tags, with the pinned
  Learn experiment stored alongside. Bare clones and fsck are independent
  restoration checks on the same physical disk. Runtime inputs outside Git
  require the upstream reproduction setup. No remote backup or release.
