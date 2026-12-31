# Reproduce QUIET

From the worktree root run `bash foundation/quiet/verify.sh` with Python 3.12, clang++ and rustc. The archived check uses no model binaries, third-party weights, solver or network. It repeats the bounded opportunity search, exclusions, independent guard checks, all recorded tactical matches, strategy replays, complete game referee, counting, diagnostic with guards bypassed, HTML generation check and notebook cells. The full-game solver grades are stored evidence. To recompute those grades use the live instructions below.

Optional `python3 foundation/quiet/demo.py --browser` uses Playwright and installed Chrome in offline mode. It traverses all 170 leaves on both a phone and desktop viewport.

## Cold graph replay

The untracked local archive work/quiet/quiet.zip contains the six Core snapshots and generic macOS runtime. Check with `shasum -a 256 -c quiet.sha256` in work/quiet. Extract the trusted archive to its own directory. From there run

```sh
chmod +x target/release/quiet
db=work/quiet/0.db
pin=$(python3 -c 'import json,sys;print(json.load(open("pins.json"))[sys.argv[1]])' "$db")
printf '["224624664461",null]\n' | python3 -I direct.py "$db" "$pin"
```

Expect `[1, null]` for board 23,041. Stored columns are zero-based. The input is a legal unfinished history and an optional commitment from this exact game and revision. A non-null output token must be carried only to the next turn after appending the played action and real opponent reply. Reset to null on a new game. The negative warning does not commit a replacement plan.

## Rebuild from local research dependencies

Use [the earlier live prerequisites](../tactics/RUN.md), including the pinned base graph, archived tapes, source-compatible experimental Learn alpha under work/alpha-learn, Rust cache, work/tactics/extract and libraries used by the previous sampling and policy code. Recomputing the external grades needs work/rc2/pons and DIRECT_BOOK pointing to the corresponding 7x6.book. No ARENA dependency. Begin with an empty work/quiet in an isolated checkout. Keep all committed results. Fresh outputs compare against archived receipts. Run from the root.

```sh
set -eu
export PYTHONDONTWRITEBYTECODE=1
p=foundation/quiet
mkdir -p work/quiet
for name in ceiling mine responses; do
  clang++ -O3 -std=c++17 "$p/$name.cpp" -o "work/quiet/$name"
done
python3 "$p/assess.py"
python3 "$p/scope.py"
python3 "$p/build.py"
for step in collect specialise persist runner examine; do
  python3 "$p/$step.py" c
done
python3 "$p/grades.py"
python3 "$p/repeat.py" c
python3 "$p/rescore.py"
python3 "$p/response.py"
python3 "$p/intervene.py" c
python3 "$p/further.py"
python3 "$p/recover.py" c
python3 "$p/cost.py" c
bash "$p/verify.sh"
```

The initial ceiling used the exposed earlier population alone. scope.py rechecks it and independently repeats it on the archived first transfer population. The scoring code stays outside the compiler. No new nomination uses any of these assessments. Timing and ZIP hashes may differ between rebuilds. The Git bundle excludes live dependencies, temporary files and the standalone binary archive.
