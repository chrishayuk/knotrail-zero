# Zero Foundation

This work starts at the published research snapshot `1d1f669`, and is now part of `main`. Six competitive profiles have executable regression fixtures. Both games now exercise the same experimental acquisition and qualification path. The first downstream tests moved in opposite directions. **No competitive player was replaced.**

[Architecture and Learn requirements](ARCHITECTURE.md) · [Protocol and amendment](PROTOCOL.md) · [Qualification report](REPORT.md) · [Acquisition notebook](Acquisition.ipynb) · [Qualification notebook](Qualification.ipynb)

## Later work

No experiment here has replaced a released player so far.

- [Native ARENA rematch](native-clock/RESULTS.md): the same network in faster code, and plain search as a control
- [Foundation 2, first trial](two/README.md): no challenger qualified. [Inspect the Othello switch](two/Intervention.ipynb)
- [Direct](direct/README.md) and [the final gap](gap/README.md): closer to ARENA without search, still behind
- [Same strategy, different columns](abstract/README.md): an argument put together from two earlier ones
- [Seven replies](relations/README.md): six new guarantees on selected positions, and no reliable gain in whole games

Some later experiments used Knotrail Learn 0.2.0-alpha.1, which is not published. Their programs cannot be rebuilt from this repository. Their recorded results can still be read.

## Competitive track

[Foundation Championship 1](cup/README.md) covers Connect Four III and
Othello I. The [offline scorecard](cup/Scorecard.html) and
[championship notebook](Championship.ipynb) use recorded games. The
[competition process](COMPETITION.md) keeps challenger training and
promotion separate from incumbent qualification.

## Run from the repository root

Use a recent stable Rust toolchain with Cargo, Python 3.12 and Node. Initial dependency resolution requires access to crates.io and the pinned Knotrail Git revision. No model downloads or training are needed. Avoid Python optimisation flags because the independent verifiers use assertions.

```sh
nice -n 17 bash foundation/check.sh
```

This builds the Learn example and competitive runners, reproduces the decision digests, checks the frozen Connect Four WASM, scores paired Othello openings, reruns both acquisition histories and executes the notebook bodies. The notebooks also open in Jupyter. For a short notebook-only path run the following first.

```sh
mkdir -p work
cargo build --locked -j1 --example foundation
python3 foundation/check_books.py
```

For full historical VI and VIII replay, use a clean checkout with a fresh target directory. The old experiment builders expect a unique release rlib and own scratch paths under work. The additional steps build the official converter from the Learn dependency checkout with its target in Zero. The input archives are read-only. The history script runs the original computations and checks the resulting traces. XIII is an accounting replay of recorded confirmation outcomes.

```sh
nice -n 17 bash foundation/check.sh history
cargo fmt --all -- --check
cargo clippy --locked --all-targets -j1 -- -D warnings
cargo test --locked -j1 -- --test-threads=1
for m in championship2 arena/bridge search-study
do
  cargo test --locked --release -j1 --manifest-path "$m/Cargo.toml" -- --test-threads=1
done
```

Use `CARGO_NET_OFFLINE=true` once all dependencies have been cached. The historical campaigns retain their original reproduction procedures at the baseline commit. 

## Opening an older repository

Before resuming a pre-0.9 learning database, convert a closed copy with `knotrail-convert --repository OLD NEW`, inspect the conversion report and verify the required pins. Keep the original and any companion files. The converter carries branch-reachable commits. It does not restore an arbitrary old session.

## Competitive interface

The Connect Four executable accepts one line of zero-based column history per position. Its arguments select the role and fixed simulation budget. The Othello executable takes one query per line with the side to move first. Supply unsigned decimal bitboards, role, seed, ply and simulations. Bit zero is A1. The result contains action and actual simulations. A forced pass is 64 and terminal is 65. Use legal boards. The local research command assumes trusted inputs.

```sh
printf '102264\n' | championship2/target/release/zero-iii guided 100
printf '34628173824 68853694464 direct 918440 0 100\n' | work/othello/zero-othello
```

Use direct, guided or champion for either game. Othello also supports uct. Direct ignores the simulation budget. The [frozen registry](results/baseline.json) binds model hashes, fit IDs, roles, budgets, openings and decisions. [All Othello games](results/games.json) include both colours in successive rows, a hexadecimal byte per action and results from Zero's seat. [The independent verifier](verify_players.py) reconstructs positions from the initial board without relying on the candidate's move generator.

This last check needs a commit and binaries that were not published. It is kept as a record.

```sh
mkdir -p work/snapshot
git archive f33a76a55365ef6b76fd10a38f1f1612ffbe9eed othello-web | tar -x -C work/snapshot
python3 work/snapshot/othello-web/build.py --check --verify
python3 foundation/players.py "$OLD_CONNECT_FOUR" "$OLD_OTHELLO"
python3 foundation/costs.py "$OLD_VI"
```

The optional checks use rustc, Clippy, wasm32-unknown-unknown and Node. OLD_CONNECT_FOUR is a release build of championship2 at 1d1f669. OLD_OTHELLO is the frozen native release candidate. OLD_VI is work/vi/learn built via the VI prepare script on Core 0.8. Existing fixtures are checked before any recorded result is updated. Timing results are machine-dependent. Avoid running the historic browser build directly over frozen files. Use a scratch checkout for rebuilds.

## Development policy

* `main` holds the released players and this research. Nothing here replaces a released player automatically. Older reports name the branch `foundation/learn`, where this work was done.
* New research should supply a game adapter, a frozen incumbent, evidence identity and an explicit comparison. Use the common library for admission and matched accounting wherever applicable. Keep solver and teacher diagnostics independent. Carry the source revision, observation order, evidence roles, operator version, parents and rejected alternatives with the result.
* A proposal may be retained, made eligible for discovery, or permitted to score under separate controls. Qualified promotion makes a predicate available for subsequent discovery by default. An explicit withdrawal records a new revision. Reopening the old pin remains possible.
* Competitive review is a separate manual gate. Require sealed paired matches against the incumbent and external controls, repeated training histories, gross acquisition and loss identities, a declared regression allowance, matched budgets, model and runtime costs, exact recovery, and native/browser parity. If inconclusive, keep research status. Archive negative results. No command in this directory changes the competitive registry automatically.
