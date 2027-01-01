# Foundation 2 · Learn alpha qualification

**Decision.** Use this isolated consumer for further net-benefit experiments. Keep the existing qualified implementation and all six Foundation 1 references. This is a migration check on known examples. No new competitive player has been qualified.

[Intervention notebook](Withdrawal.ipynb) · [Protocol](PLAN.md) · [Machine-readable receipts](results/)

## What actually moved

The separate Cargo workspace builds the unchanged Zero library and historical example with Core 0.10.2 and Learn 0.2.0-alpha.1. The source corresponds to the supplied LEARN-INVENT-008 engineering snapshot identified as 38e73612. The build checks its manifest and nine source files. No dependency or code outside this folder was changed.

For a fresh [trial](src/live.rs), Zero generates the candidate, runs its private Core branch, compares paired continuations through Learn and applies the existing full-coverage positive-net rule. The production of labels, acceptance test and game mechanics belong to Zero. A nominated definition starts with scoring and parent access disabled. [The consumer](src/main.rs) writes its immutable trial snapshot and source references into the same Core repository as the player. Learn records Acquire and Qualify even for refusals. A child cites the actual promotion grant. Other previous offers constrain nomination and are recorded as acquisition dependencies.

The consumer reopens Learn's current view to set the two native permission bits. It compares definitions, acceptance and permissions on the next step and on export. A direct legacy mask edit outside the ledger stopped continuation in both games. Learn reports prior private-panel reuse after the first trial. Unknown older origins stay unknown. These diagnostic flags do not silently change the registered acceptance test.

**Boundary.** One writer, linear main history, disposable private trials. Publishing a trial, recording decisions and materialising permissions currently require several commits. An interruption can leave a partial step. Keep the last completed checkpoint and resume from a copy. The legacy binary can bypass the consumer, so it is unsuitable for writing the same experimental store. Production adoption needs atomic publication or a recovery protocol, independent permission checks at every entry point and a portable approved dependency. The fitted historical selectors and the separate strict-preservation training route have not been replaced.

## Fresh acquisition against frozen training panels

| Comparison | Connect Four | Othello |
|---|---:|---:|
| [Original two-game cycle](results/learn-training.json), accepted / proposed | 2 / 10 | 5 / 10 |
| Same cycle, decisions inspected after training | 768 | 768 |
| [Three Foundation 2 net-benefit fits per game](results/learn-refit.json), accepted / proposed | 1 / 26 | 6 / 30 |

All 76 trial comparisons matched on the shared behavioural fields, including the proposed rule, gain, search count, qualification and permissions. The six net fits matched every exported model and the two early stops. The two longer-panel cycle checks also resumed from step five in separate directories, matched all remaining steps including pins, and compared final move digests with the old consumer. Added history events necessarily change revision IDs between layouts. No sealed assessment results went into nomination. This reuses the established predicates and game-side enumeration. The previous experimental PositiveSearch worker is a historical comparison, not part of Learn alpha.

## Five historical regressions

| Experiment | Test and observation |
|---|---|
| [VI](results/learn-history.json) | The same two bytes, 3 and 16, had no scoring permission. Giving or withholding parent access left the initial decision digest identical. Both later teaching blocks matched their own archived outputs and diverged between arms. This checks the history 0 mechanism only. |
| [VIII](results/learn-history.json) | The native verifier compared 42 scores on 22 states per branch at position 296. The refit lost the guarantee. Restoring the complete original and replaying from the earlier checkpoint independently recovered the exact original pin and score digest. |
| [Board 194](results/learn-transitions.json) | Both policies emit H1 after F8 F1. Allowing the invisible switch saves history 0 and costs history 1. Across 6,144 paired history-root observations, 23 guarantees gained and 29 lost. Roots recur across six histories. |
| [Ancestry](results/learn-ancestry.json) | All 444 frozen controllers reconstructed. All 420 label-source checks matched. At depth eight, alternating panels avoided immediate overlap but all 16 opening origins recurred indirectly in each history. Ancestral separation and cross-fitting had zero overlap at that boundary. |
| [Coexistence](results/learn-coexistence.json) | Eight lines per path and stable first-on-ties selection gave 670, 698, 698, 720, 721, 721, 764 and 764 wins across all eight prefixes. The last library gained 94 and lost zero against the initial policy on 2,048 roots. |

[Withdrawing VALUE fit 1](results/learn-withdraw.json) through Learn left the other seven grants intact. The library dropped to 721 wins, with exactly 43 losses. Reopening the earlier pin restored all 2,048 selected path identities and results. Withdrawal also reduces work. At equal total line count the two VALUE policies scored 761 or 763 depending on tie order. The larger library's advantage over these controls remains unresolved.

The preservation argument requires following the selected policy. A guaranteed policy wins every sampled continuation under the same conditions, so a later path cannot displace it on score under incumbent-first ties. This says nothing about switching later in a game.

| First-use estimate minus realised credit, pp | 1 stage | 2 | 4 | 8 |
|---|---:|---:|---:|---:|
| Reused | −0.97 | +4.44 | +7.01 | +8.46 |
| Direct | −0.97 | +0.97 | +2.25 | +2.26 |
| Ancestral | −0.97 | +0.97 | +0.36 | +0.49 |
| Cross-fitted | −0.97 | +0.86 | +0.42 | −0.11 |
| Prospective | −0.41 | +1.62 | +0.77 | +0.44 |

The [original primary contrast](../ancestry/README.md) remains inconclusive. This is exact reconstruction of the same data. Learn checks declared groups only. Each cross-fit label is checked against the opposite fold's actual producer ancestry. Execution suffixes are retained separately. The closure is bounded to this controller study. Shared older players are outside it.

Historical artefacts remain immutable. VI and VIII run the original native operators on disposable copies with Learn comparisons or replay grants. Board 194 and coexistence use archived actions, continuations and independent game-rule proof checks. Ancestry reconstructs the fitted projections and replays both examination panels using persisted definitions. It does not regenerate the games. Replay authority never qualifies a player for deployment.

## INVENT-008 development probe

[Preregistered task](PLAN.md) · [Code](invent.py) · [Trial log and scores](results/invent-othello.json)

Two consumers originally identify legal squares available only to Black. Only the second should switch perspective. For instance, in game 31 of seed 820092, Black could use C2, D2 and H2 on the second row. White could use D2, E2 and F2. Both consumers originally return C2 and H2. After the local edit the first still returns C2 and H2, while the second returns E2 and F2. In the adverse control the required answer is D2.

The unmodified external research worker found that changing the shared body satisfied the new teaching objective but spoiled 42 of the first consumer's 49 answers. Duplicating and redirecting the second use preserved the first. An input permutation captured from a separate empty-set guard was admitted for discovery only.

| Target | Fresh proposals / visits | With prior | Revised answers | Original consumer retained | Fixed port swap |
|---|---:|---:|---:|---:|---:|
| White only | 14 / 4,116 | 1 / 294 | 256 / 256 | 256 / 256 | 256 / 256 |
| Both colours | 15 / 4,410 | 15 / 4,410 | 256 / 256 | 256 / 256 | 92 / 256 |

The transferred edit failed 42 of 49 teaching cases for the second target. The worker refused it and found intersection. A fresh search and a search with the prior ended at identical pins per target. Acquiring the source edit itself took 10 proposals and 2,940 visits, excluding initial fitting and overhead. Visits measure worker operations. No overall runtime advantage has been established.

**Interpretation.** The worker accepts a fixed 7 × 7 grid. We found one reachable three-cell example per input pair in separate games. The truth tables and final pins match Learn's existing control exactly. The source and target use the same 49 teaching origins, flagged by Learn. Two further 128-game panels supply eight-cell masks outside the grid with 96 and 98 distinct input pairs respectively. A separate Rust bitboard check verified every legal trajectory and mask against the Python ray walker.

This is an application of an existing edit mechanism on new game inputs. Humans supplied the legal move generator, masks, objectives, operator vocabulary, edit opportunities and transfer decision. The learner selected an implementation. No game utility, autonomous choice of objectives, new winning strategy or advantage over the right hand-coded swap follows. INVENT is a separate research executable, outside the alpha API.

**Next experiment.** Freeze a real acquired Zero predicate with multiple consumers. Permit a bounded set of edits to its operand references and applicability. Generate candidate labels from paired game continuations. Hold out whole opening origins throughout the ancestry. Compare no change, fixed swaps, a fresh search and inherited proposals under the same cap. Require improvement against the incumbent under the actual deployed repetition policy. Measure sibling losses separately. The current fixed-grid worker needs a way to accept irregular, noisy examples before this would test consequential learning.

## Reproduction

Use a dedicated Zero checkout based on e812ffc6 with this folder, Python 3.12, NumPy 2.4.2, Rust and cached crates. The tests here used rustc 1.98.0. The notebook's default cells use only the Python standard library and the repository receipts. Its optional native cell uses the same build script as the suite.

Run from the worktree root. Set LEARN_ALPHA to the absolute path of LEARN-INVENT-008/engineering/crates/knotrail-learn before first use if the sibling directory layout differs. The script links it under ignored work/alpha-learn and verifies [source hashes](alpha.sha256). Keep this checkout separate from other builds as the original scripts expect target/debug/examples/foundation.

```sh
bash foundation/alpha/check.sh
python3 foundation/alpha/invent.py
```

The first command covers both games, ancestry, transitions and coexistence. INVENT separately requires the supplied native bin/transition at the snapshot root and checks its SHA-256. No worker is distributed here.

For VI and VIII, the prepared worktree already has four historical executables. [Native hashes](native.sha256) identify the exact local copies. In a new checkout rebuild these dependencies with the historical build section of [the frozen script](../check.sh) using the root manifest and original git dependency. Alternatively copy those four files from a verified local Foundation checkout, retaining their relative paths. Run the full suite with the extra history argument.

```sh
shasum -a 256 -c foundation/alpha/native.sha256
bash foundation/alpha/check.sh history
```

Rebuilds can differ at the binary level across toolchains. Behavioural comparisons use the saved receipts. The historical verifier also checks XIII. The last warm full run took 153.24 seconds elapsed, 192.31 user CPU seconds and 7.41 system CPU seconds for the suite including 39 library tests, excluding the separate INVENT probe. These figures are verification costs, not a benchmark against the old build. Assertions must remain enabled. Transient SQLite stores are discarded after cold reconstruction. Repeat runs compare every result JSON with the committed copy. No production promotion or retirement is authorised by these checks.
