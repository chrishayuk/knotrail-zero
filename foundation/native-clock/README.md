# Native ARENA · pre-filming qualification

[Registration](PROTOCOL.md) · [Frozen run hashes](inputs.sha256) · [Runner](clock.py)

Commissioned 31 December 2026. No outcome claim until all four clocks and
both entrants complete. The benchmark uses the Foundation Championship 1
panel, with its 25 ms matches kept separate. The two macOS jobs run at nice
17 in independent groups, one active CPU player each. No login item or
automatic restart. The guard suspends a group on memory pressure, low free
disk or high overall or QLM process load. Sleep pauses progress. Logging out,
restarting or a worker error may require resuming manually.

From the Foundation worktree root, inspect the existing run without changing it.

```sh
python3 work/long/clock.py status
tail work/long/work/iii/resources.txt
tail work/long/{0,1}.err
```

A complete colour pair is the smallest committed unit. Files in work/long/pairs
hold the manifest digest, opening index, time in milliseconds, entrant and
two [path, signed result, timing] records in Foundation 1 order. Inputs
are hashed on resume. On completion the last worker replays every pair and
writes work/long/results.json with W/D/L, opening-paired intervals, actual
mean simulations and CPU, and paired Learn comparisons. Run
`python3 work/long/clock.py finish` for independent regeneration after
completion. A missing pair fails closed. No push, tag or change to the site.

To pause, create work/long/PAUSE and let both shards exit after their current
pair. Do not change the binaries, starts or code. For a stopped worker only,
remove its inactive launchd registration with
`launchctl bootout gui/$(id -u)/org.knotrail.zero.nativeclock.0` (or .1).
Move PAUSE aside before resuming with `bash foundation/native-clock/start.sh 0`
or `bash foundation/native-clock/start.sh 1`. A resumed worker independently
rechecks previously completed pairs. In another clean checkout first run the
[Foundation 1 setup](../cup/REPRODUCE.md), then
`bash foundation/native-clock/stage.sh` once before starting either shard.
A different compiler may produce different binary hashes. Treat this as a
new experiment, never combine shards from different builds.
