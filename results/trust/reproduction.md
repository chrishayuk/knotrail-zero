# Reproducing TRUST

## Without training data

From the repository root, with Python 3.11 or later and assertions enabled, run

```sh
python3 scripts/trust-audit.py | diff - results/trust/summary.txt
python3 scripts/trust-view.py
```

[Open the comparison](explorer.html) in a browser. It runs offline and contains only aggregates. The audit checks prior manifests, support thresholds, admission decisions, player files, panel totals, and the paired resampling calculation. An archive of each changed frozen source is under `previous/`. INTERFERE used the earlier versions of interfere.rs, context.rs and examine.rs. The TRUST freeze used the earlier trust.rs. The original sealed run and match jobs used the frozen executable. The frozen reflection table allocated ten counters for eleven fields. The final field (move and next controller both mirrored) was missing. The corrected replay uses the same four spent keys, exclusion mask and unchanged rules. Compare all earlier fields with the original rows in `previous/mirror-*.txt`. The separate post hoc probe uses qualification data only.

To execute the qualified revision for history 102 with the portable bank, run

```sh
cargo build --release --locked --bin zero
target/release/zero select --stage continue-adv-cap-acc-inter-move \
  --file results/accumulate/players/102.zero \
  --rules results/trust/rules/102-adaptive.txt --start 4443 --replies 5
```

This example returns move 5 and owner 3. Columns are one-based in the command. The model plays before each supplied reply. During play the selector receives no recorded boards, games, solver values or support counts. The rule file uses the existing exceptions-v1 reader. A header alone delegates every choice to A+B. Histories are separate players. A rule set must stay paired with its own bank.

## Full experiment

Restore the historical scratch inputs described in [INTERFERE](../interfere/reproduction.md), including the INTERFERE root mask, the six teacher board streams, the original selector inventory and cross-history policies. Check the parent inputs against [calibration](../handoff-replica/calibration.sha256), [historical inputs](../accumulate/inputs.sha256) and the [prior mask](../interfere/mask.sha256). The aggregate audit does not require these scratch inputs. From the repository root run

```sh
bash scripts/trust.sh
```

Use unused WORK and OUT directories, optionally set THREADS, or pass `--fit-only` to stop after qualification and its explanatory probe. The script compares the regenerated waves, candidates and aggregate evidence byte for byte, excluding CPU times. Reusing the recorded keys reproduces a spent examination. Never treat these panels as fresh or train on them. The original registration used `python3 scripts/trust-freeze.py results/trust work/trust` between support and seal. The script refuses to replace an existing freeze. A subsequent study must extend the exclusion mask by replaying all four spent keys as well as retaining the qualification exclusions.

## Reading the evidence

* `scores-*.txt` counts gains and losses against A+B. Acquisition has a single source. In each wave source 0 is weak search and source 1 uniform legal play. Files number the waves from zero. Total leaves refer to retained original leaf IDs before collapsing identical branches.
* `support-*.txt` numbers non-default leaves within a history by address and false-first traversal. An intervention reverts all occurrences of one leaf to A+B. A gain may depend on multiple leaves, or redundant leaves may each be individually dispensable. A recorded harm requires a full-tree loss against A+B and rescue on removal. No recorded harm is a weak condition.
* `probe.txt` tests each accepted leaf alone and with just that leaf removed from its qualified draft. This post hoc investigation uses only the two qualification waves. Necessary and sufficient columns restrict to the qualified player's actual gains. Whole-player totals must match the original scores by wave and source. No candidate was changed.
* `audit-*.txt` and `clusters.txt` hold sealed counts and paired histograms of the number of successful histories per board, grouped by panel. Step fields use A+B as parent. Attribution files apply the original one-leaf intervention to the full tree on sealed positions. They never enter training.
* `mirror-*.txt` tests complete reflected wins. On gained proofs the site count deduplicates board and incoming owner within a root. A changed decision differs from A+B in move or controller. The same-leaf count requires a changed decision in both orientations. Move and owner comparisons include reflected decisions that fall back to A+B. These site counts are dependent observations.
* `play-*.txt` uses conventional MCTS with 100 simulations. Each history plays both colours on all 2,401 opening sequences for each opponent seed. A draw earns half a point. CPU time covers the decision, with no solver or proof replay in the loop. Shared host load makes timing descriptive.
