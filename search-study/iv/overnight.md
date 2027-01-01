# Deferred CPU comparison with native ARENA

**Prepared only.** This is a new event using the existing Zero III Guided
root-only configuration and the same external checkpoint as Championship
II. The opponent now uses the C++ Accelerate implementation on one CPU
thread. The [fixed-count replay](results/native.csv) found identical root
moves and seven visit counts in 32 comparisons at 1,000 simulations and
four at 10,000. The four starts are also in the 32. This is a preflight
sample. Timing, response positions and unobserved paths can differ.

Use only the existing released Championship II openings in their recorded
order. Both colours, first 256 pairs at 25 ms, all 512 pairs at each of
100, 250, 500 and 1,000 ms, for 4,608 games. Rotate clock order by opening
index. Primary result is the Zero score at one second. Secondary results
include the other clocks, differences from the Python event at matched
openings, achieved processor times and simulation counts. Use opening
pairs as units for normal 95% intervals. Avoid interim testing. These
are paired runtime comparisons on reused starts, with no new holdout
claim. Preserve both older championships separately.

## Start only when compute is available

From the repository root on the prepared Mac, run the following **later**.
The example limits one session to six wall hours. This is a slice of
the event. Repeat the same command for subsequent windows.

```sh
bash search-study/iv/overnight.sh 6
```

The wrapper checks the [pinned local binaries and inputs](results/clock-inputs.sha256)
and any partial ledger first. Python assertions must be enabled. The
[pressure guard](../iii/guard.py) lowers priority and pauses under pressure.
Both engines are resident, with a single serial stream of move requests.
Warm both engines after each restart. A player receives cumulative per-turn
process CPU credit within its game, carrying previous overrun forward.
The clock includes each engine's internal decision time. Protocol overhead
and time waiting for the other player fall outside the clock.

The run directory is `work/iv/native-championship`. To request a clean
pause during an active run, create a file named `pause` there with
`touch work/iv/native-championship/pause`. Rename that marker before
resuming. There is an exclusive lock. A time limit or pause takes effect
between pairs. A killed process can lose the in-progress pair. Each
completed two-colour pair is checked and atomically renamed from a
temporary file. Earlier completed pairs are read back and never recharged.
Leave the engine binaries, paths, weights and inputs unchanged. A hash
mismatch requires investigation before resumption.

## Independent replay

The [standalone referee](audit_clock.py) needs only standard Python,
a copy of the event folder and the released openings file. It checks
contiguous order, both seats, gravity and wins with bitboards, final
scores, positive simulation counts, and cumulative CPU records. It
reports achieved means per engine and the paired Zero score for each
complete clock. It can be run on partially completed files without
`--complete` or the index output. For a final independent index run

```sh
python3 search-study/iv/audit_clock.py work/iv/native-championship --complete --write-index work/iv/native-complete.sha256
(cd work/iv/native-championship && shasum -a 256 -c ../native-complete.sha256)
```

Retain the index independently. Use `--openings FILE` for an external
copy. The runner's separate grid referee writes summary.csv in the event
folder. Recorded CPU readings can be checked for consistency, not
reconstructed from the moves. Hashes detect changes against a retained
copy and do not authenticate the original machine.

## Four-game rehearsal

The isolated smoke panel ran twice through the runner, using the cached
pairs the second time. Replay the [archived files](results/rehearsal)
and inject failures in disposable copies with

```sh
s=search-study/iv
python3 "$s/test_clock.py"
python3 "$s/audit_clock.py" "$s/results/rehearsal" --smoke --complete
(cd "$s/results/rehearsal" && shasum -a 256 -c sha256)
```

The rehearsal has no competitive interpretation. The full run directory
and all production records are separate.
