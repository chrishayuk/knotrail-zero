# Overnight handover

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
