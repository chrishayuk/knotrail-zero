# Championship II reproduction

Use the repository root. The [protocol](../results/championship2/protocol.md)
and [input hashes](../results/championship2/protocol.sha256) were frozen at
7ad7679. The executable embeds the two autonomous DISCOVER inputs originally
identified by [this manifest](../results/discover/players.sha256). The compact
binary retains the experimental serializer's header. Neither this name nor the
new source folder implies a privileged fit. See the [training provenance](../results/represent2/renewal.md)
and [discovery inputs](../results/discover/models.json).

## Verify existing records

Use Python 3.12 with assertions enabled. The independent referee checks legal
moves, terminal outcomes, start and colour order, trial counts and CPU
allowances. It reads the original Championship I metadata to label the
historical players. To recheck WDL counts, supply the Pons file described
in [crossover](../results/crossover/README.md) under work/crossover. Without
the file only the archived solver aggregates are available.

```sh
python3 championship2/audit.py
python3 championship2/compare.py
git diff --exit-code -- results/championship2 arena/Players/championship2.json
cargo build --release --locked --manifest-path championship2/Cargo.toml
cargo test --release --locked --manifest-path championship2/Cargo.toml
cargo clippy --release --locked --manifest-path championship2/Cargo.toml --all-targets -- -D warnings
node championship2/web/verify.mjs
```

With the original local DISCOVER data, run `python3 championship2/replay.py`
for the full 27,784-decision holdout. The engine accepts one zero-based
sequence per line. An empty line means the initial position. For example,

```sh
printf '13402631126055463\n' | championship2/target/release/zero-iii direct
printf '13402631126055463\n' | championship2/target/release/zero-iii guided 100
```

The columns are move and process CPU microseconds. Champion uses the same
interface. The filter mode is for the earlier witness player only. The
meter accepts a CPU allowance in microseconds followed by a space and the
sequence. It returns the move, simulations and CPU time.

## Run a replication

Use a clean working directory with a fresh work/ii folder and local
crossover assets, including arena.pt, pons.json and ARENA.moves. Use the
same PyTorch environment as the original Clock Cup. The historical drivers
need the Rust dependencies cached for offline builds. Run the commands
sequentially to limit load. Change the worker count for the available CPU.

```sh
cargo build --locked --release --example challenge
python3 championship2/openings.py
python3 championship2/bench.py
python3 neural/second_controls.py
nice -n 12 python3 neural/cup2.py work/ii/timed --workers 12
```

The opening check uses the existing reserve exclusion generator and checks
its digest. No reserve is sent to a player or solver. The field script
copies the historical driver under work/ii, adds a single stage for the
new players and compiles it there. It reads the original finalists without
editing the sealed research sources. Its random rollout streams are keyed by
seat and game. A completed schedule is protected against overwrite. To retry
only a missing stage pass its name, for example `league`. Timed matches resume
at pair boundaries. Use `python3 championship2/audit.py progress` for a
score-blind audit of completed timed pairs. The initial Direct result is
visible. CPU timing, observed counts and clock outcomes can vary.

For a new run use a disposable checkout for analysis. Copy work/ii/fixed/*.txt,
work/ii/controls/*.txt and work/ii/timed/games-*.txt into its results/championship2
and rerun the audit and comparison commands there. Leave the frozen results
in the reference checkout intact.

## Web handoff

The committed Wasm module uses wasm32-wasip1 with SIMD. Rebuild with Rust,
the installed target, Zig 0.15 and Bash using `bash championship2/web/build.sh`.
Its scratch copy uses a monotonic clock in place of the native thread timer.
Fixed-simulation inference never calls that timer. Run the Node check after
rebuilding. The ES module accepts a Uint8Array or ArrayBuffer and returns
a synchronous decision function.

```js
import { createPlayer } from "./zero-iii.mjs";
const play = await createPlayer(await (await fetch("./zero-iii.wasm")).arrayBuffer());
const move = play("direct", "13402631126055463");
const reply = play("guided", "1340263112605546330", 100);
```

Use direct or filter with zero simulations, guided or champion with 1 to
10,000 simulations, default 100. Both input and returned column use digits
0 to 6. Invalid and terminal boards throw. Prefer a worker for long searches.
No network service or neural weights are required.

Run `bash championship2/web/export.sh` to collect the handoff in work/ii/site.
Serve that folder over local HTTP and open discovery.html. Test with
`python3 championship2/web/browser_test.py` using Playwright, optionally
setting CHROMIUM to an installed browser executable. The standalone recorded
replay remains in inspect.html. All material is for review before publication.
