# Reproducing SYMMETRY

## Portable evidence

From the repository root with Python 3.11 or newer and assertions enabled, run

```sh
python3 scripts/symmetry-audit.py | diff - results/symmetry/summary.txt
```

This verifies the prior freezes and historical bank digests, reconciles the spent diagnostics with TRUST, and reconstructs the tables, pairing and bootstrap intervals. [The explorer](explorer.html) works offline. No new sealed board is included. Prior Rust sources changed for this study are preserved under `previous/`.

For a direct decision, use the existing portable bank and the rules in this study. No training history or solver is needed.

```sh
cargo build --release --locked --bin zero
target/release/zero select --stage continue-adv-cap-acc-inter-trust-sym-move \
  --results results/symmetry --history 102 --arm locked --start 4443 --replies 5
target/release/zero select --stage continue-adv-cap-acc-inter-trust-sym-move \
  --results results/symmetry --history 102 --arm locked --start 4445 --replies 3
```

The reflected examples return columns 5 and 3 with controller 3. Columns are one-based. Each reply follows one player action. Orientation codes 1 and 2 carry the original and reversed frame. Code 0 carries no frame. Use `--arm shared` for the shared-score candidate. The CLI loads all controls for convenience. The shared scoring calculation itself requires only the frozen bank and game transformation.

## Experimental replay

The complete run requires the scratch inputs of [TRUST](../trust/reproduction.md), including its two qualification waves and exclusion mask, the six teacher board logs and historical player inventory. Working directories are local and excluded from Git. To replay into unused WORK and OUT directories from the repository root, run

```sh
bash scripts/symmetry.sh
```

Set THREADS to control concurrency or use `--diagnostics-only` for the spent panels and fit. Replay checks the rule files, spent diagnostic inputs, explorer, sealed results and match records byte for byte except timing. The initial run used `python3 scripts/symmetry-freeze.py results/symmetry work/symmetry` after diagnostics and before drawing any new keys. The reproduction script reuses those spent keys. Any future examination must exclude the 7,115,154 roots in the mask plus the 2,400 registered here, including their reflections. This exclusion concerns recorded roots. Shared transient descendants are possible.

## Measurement details

* Each `specialists` file reports both original and mirrored root scores through argmax sets. A tied top is counted if present in either orientation. The matching score under reversed tie order is computed on the reflected board. The `route` file compares the full sorted feature vectors, including controller and support masks. A leaf identity includes address, tree path and selected action. The first five specialists and optional historical gates are separate.
* Each `breaks` row is one lost A+B guarantee. Root numbers are zero-based indices into the retired TRUST draws. Choose the first opponent response in legal order that still defeats the reflected player, until the first nonmirroring move. The original player must win along that same response sequence. Report the decision index, count of earlier owner disagreements, incoming owners, addresses, action availability, exact ties, and three interventions. The order and owner checks compare columns locally. Only the final intervention re-verifies a complete win after a one-site change. It copies both column and next owner. An unavailable move can be injected for diagnosis but cannot be chosen by a selector limited to the existing proposals.
* The explorer re-scores legal columns from the plain policy files and reconstructs the base move from the bottom five bits of each recorded address. It checks each mask and availability against the trace. All 233 opening failures had addresses permitting that reconstruction. The score toggle changes the displayed proposals. Only the frozen intervention has a guarantee in this display. Regenerate with `python3 scripts/symmetry-view.py` after preparing the local spent roots.
* The `exposure` table has one row per TRUST qualification wave and generator. Source 0 mixed random moves with conventional search, source 1 played uniformly. The two-decision window covers the root and all nonterminal replies to the unchanged first A+B action. The proof-visit column is conditional on short-circuit traversal, so it is unsuitable as a population exposure denominator. Opening gains are wins over A+B where the exception changed the root.
* The `fit` rows count distinct board and incoming-controller sites. An unavailable move is excluded from both fits. The owner-unavailable field counts representable columns whose original outgoing controller could not be reproduced. Both fits use the same row count, maximum depth and learners. Fitted sizes and training CPU can differ. The additional orientation is never counted as an independent game.
* Each `exam` row is one history, policy and panel. Original wins are primary. Reflected wins and the intersection measure invariance. Entry additions split into recovery and discovery relative to the **unreflected** recorded inventory of specialists, gates, prior historical configurations, cross-history controls, earlier tables and contextual models. Composition counts wins beyond the tested individual components and can overlap recovery. A win outside that inventory may still be a reflected historical strategy. The separate beyond-pair column requires both A+B orientations to fail. No mirrored cases enter the original counts twice.
* The `clusters` table groups identical vectors of win counts per board across six histories. Within each of the four panels, 4,000 paired resamples keep the six histories together. Intervals condition on these banks. Playing score awards half a point for a draw. Per-call thread CPU covers the player decision under concurrent load. The shared implementation scores both frames and invokes the standard router, which also computes ordinary proposals internally. No equal-time conclusion follows.
