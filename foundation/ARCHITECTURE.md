# Zero Foundation architecture and migration ledger

## Ownership

The public baseline is `1d1f66982738a58a112e9e4ff1e9cbe212121937`. The [inventory](results/inventory.tsv) enumerates all 352 Rust and 665 Python files at that commit, including support code. Recreate it with `python3 foundation/inventory.py`. Counts describe tracked source files. One historical experiment can generate several temporary executables from the same source.

| Area | Responsibility and disposition |
|---|---|
| Core | Ordered graph records, immutable commit identity, repository storage, private branches, pin restoration and graph execution. Use the public crate at exactly 0.10.2. A backup includes the indexed packs. |
| Learn | Experimental 0.1.0 at [PR 167](https://github.com/chrishayuk/knotrail/pull/167), commit 56ecf21478a6bd8b935a72377f8bb58ecd0be546. Use public compare, Subject, qualify and replay::reopen. No source imports or local patches. |
| Zero | Environment, evidence adapters, executable game computations, choice of proposals, outcomes, objectives, self-play, search, exact assessment and the decision to promote. Both games share [one acquisition API](../src/foundation.rs). |
| Arena | Frozen consumers of exported players. It has no write access to learning revisions. |

## Source audit and consolidation decisions

| Source | What is there | Maintenance decision |
|---|---|---|
| src/game, arena, mcts, selfplay, starts, model, policy, mind, rng | Game state, candidate evaluation, populations, templates, simulations, timing | Maintain in Zero. The Othello build uses the same model, policy, RNG and MCTS sources. It selects the TWIN prior and leaf hooks in scratch storage. Source guards fail closed if these hooks change. Move them to typed callbacks before changing search semantics. |
| src/learn, teach, cycle, setup, gate, plan | Value weight optimisation, template growth, policy imitation, teacher calls, loop schedule and adaptive match gate | Preserve the working training API. Its optimisation and sequential match stopping have different contracts from the new paired consequence gate. Learn currently supplies neither optimiser nor sequential test. |
| src/knot and src/bin/knot_check | Executable match and search graphs, progress, trial branches, restoration | Retain the historical graph schema and progress protocol. New authority records use the same Core repository and Learn exact-pin reopening. Delete no legacy readers until old checkpoints round-trip. |
| src/bin/zero, especially retain, consolidate, rehearsal and descendants | Research CLI for recovery, repair, selection, alternatives, specialist repertoires and retrospective counterexamples | Archived experiment entry points. Preserve the 110 retention files. No second active authority implementation. New work imports foundation. |
| src/exam, solve, strategy, tactics, src/bin/perf, tests | Assessment, guarantees, clocks, compaction and regression fixtures | Verification only for this path. Core compact now accepts extra retention roots. The disposable benchmark copy passes an empty list and retains all branches. |
| examples, scripts, results | REPRESENT and DISCOVER fitters, competing solvers, relationship composition, teacher controls, audit and release scripts, embedded historical reconstructions | Archive fitters as the record of each scientific intervention. The live Championship II binary still imports the relations executor. Never use teacher artefacts as player sources. |
| neural, championship2, arena/bridge | External controls, frozen competition and native integration | Independent controls and player surfaces. No neural component contributes to the six profiles. Refresh lockfiles only where the path dependency changed. |
| search-study root, src, iii, twin, othello-replay | Search sweeps, teacher-free discovery, policy comparisons, specialist benchmarks and independent referees | Preserve game logic and independent validation. Frozen source generation is historical. New qualification uses Learn. |
| iv, persist, use, consume | Game port, persistence discovery, fixed point, observation consumers and Zero V revision graph | Retain the Rust operators and acquired catalogues. Python assembly and old receipt logic remain replay dependencies. |
| intuition, inquiry, continuity, judgement, address, value, acquire | Execution features, counterfactual datasets, interactions, navigation, local judgement, distillation and reconsideration | Maintain qualified model inputs only. Training and analysis scripts remain reproducible controls. |
| vi, vii, viii | Priority directory, assignment, re-learning and regeneration | Use the original native operators with the shared comparison and reopening adapter. Old comparison scripts remain independent oracles. |
| ix, x, xi | Curricula, retention, candidate gates, subset and refit controls | Preserve rejected alternatives and diagnostics. Superseded ad hoc aggregate admission checks are excluded from the new path. |
| xii, xiii, xiv, xv, xvi | Disagreements, trees, family transfer, calibration and proposed contribution measurement | XII supplies paired evidence. XIII supplies assessment only. Context prediction and authority calibration stay experimental. XVI has a requirement note, no active training job. |

The new code contains a single predicate search, a single admission policy and a single repository implementation for both games. Independent Python evaluation checks the results. This is deliberate duplication at the test boundary. The public inventory produced no pair of live, interchangeable legacy trainers with established equivalence. No historical trainer was deleted or silently redirected. Frozen scripts that require Core 0.8 must run at the baseline commit. This leaves further consolidation work before retiring the old CLI.

## Repository contract

Use one writer. The local database branch called main is the accepted **experimental** lineage. This name has no effect on Git. Each proposal gets a deterministic trial branch under trial/<commit>. Its parent is the precise incumbent revision. Learn checks paired identifiers and reports gross improvements, harm, coverage and net change. Zero requires positive net value and full coverage. A failed trial retains its private pin and a closed permission record. A repeat after an interrupted publication reuses the same trial. Opening an older decision does not change the writer.

Node 1 indexes the game, count and chunk count. Evidence starts at 10 and contains ordered observation vectors, actions, rollout pairs and source hashes. Predicate nodes start at 10000. A requires edge identifies a parent whose activation is used in a conjunction. Decision records start at 1000000. Rust interprets predicate records after checking the graph dependencies. VI additionally executes the historical Core compute operations. Learn checks the consumer's reported work and inputs. It cannot attest to hidden reads.

Call begin once, acquire with explicit discovery and execution flags, change permissions on qualified entries, restore the current game-specific program or inspect an exact pin. The convenience step enables both permissions after private admission. This is a research default, never a competitive release. The most recent applicable scoring rule decides between the two actions. A withdrawn parent remains available to existing descendants. Rejected rules cannot be enabled. Use a new revision for changes. Original records stay accessible. The bounded search tries previously untried predicate identities. A structurally identical rejected predicate is not reconsidered here.

## Learn coordination and next steps

Requirements sent to the Learn agent. These are requested contracts, pending shared implementation.

1. Carry a versioned evidence receipt, generator revision, episode identity, roles of the panels, paired sampling unit and budget into a resumable proposal. Distinguish replay from regenerating experience.
2. Preserve eligibility, acquisition order and displaced opportunities separately. VI physically rewires the priority directory at advance time. Ordinary screening remains possible. A single omission comparison cannot express arbitrary multi-offer reordering.
3. Keep a durable lifecycle for private trials, refusal, suspension, qualification, promotion, withdrawal and restoration. A promoted discovery is always available to future learning by default. Preserve provenance, conditions of use, qualification population, costs and parent dependencies. A subsequent withdrawal must be explicit and reversible.
4. Record the supplied and displaced outputs and paired consequences, including coverage gaps. A general matched score can support games or language without importing a Zero type. Keep costs, calibration strategy and thresholds consumer-owned.

Next migrate the receipt and permission lifecycle once Learn exposes it. Require identical decisions, predicate ancestry, masked replay and continued learning on identical observations. Then replace historical wrappers one at a time with equivalence fixtures. Keep the legacy baseline for reproduction. Resume XVI on this path after a general authority experiment can record the [full contribution contract](../search-study/xvi/CONTRIBUTION.md).
