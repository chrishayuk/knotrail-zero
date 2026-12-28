# Reproducing ACCUMULATE 009–016

[Design fixed before the draw](protocol.md) · [Frozen dependencies](freeze.sha256) · [Parent studies](../accumulate/README.md) · [Changes from A+B](deltas.txt)

Run the aggregate audit from the repository root with Python 3.11 or later. It checks the source snapshots and earlier manifests, trial budgets, training counts, strategy transitions, panel sums against board clusters, intervals and game scores. It needs the repository files alone.

```sh
python3 scripts/behaviour-audit.py
```

Use the retained working inputs from [ACCUMULATE](../accumulate/README.md#verification-and-reproduction) to regenerate the larger experiment. Its sorted mask of 7,089,170 roots must be present under `work/accumulate/mask` along with the historical model and teacher inputs. The learner reads the historical teacher population. Only the qualification stage rebuilds spent examination boards from their keys. It adds the four previous panels to the exclusions and checks the next four draws. No tactical or solver answers enter fitting. Exclusions cover recorded roots up to reflection. Descendants can recur.

```sh
bash scripts/behaviour.sh
```

The default run compares all training files and all fresh-panel aggregates byte for byte against the recorded study in unused directories. CPU timings vary. Use `WORK=work/check-fit OUT=work/check-fit-data THREADS=4 bash scripts/behaviour.sh --fit-only` to repeat just the acquisition and consolidation phases. The optional `--fresh` pilot redraws from this study's exclusion mask. For a future sealed campaign include the 2,400 now-spent roots as well.

## Running one compact direct player

The frozen bank supplies all executable behaviours used by a deployed table. One byte per cell holds the selected action. A sparse delta contains just the changes from A+B. The archive variant needs zero to five changes per history. The illustrative history 101 command uses the [saved bank](../accumulate/players/101.zero) plus its exact [delta](deltas.txt). No historical checkpoints, training data, search or solved answers are required during play.

```sh
cargo build --release --locked --bin zero
target/release/zero select --stage continue-adv-cap-acc-recommend \
  --file results/accumulate/players/101.zero --delta v1/52.4,324.4,356.4,580.5 \
  --start 4443 --replies 5
```

This returns column 4 and owner 1. Columns are one-based. Each reply follows a move by the model, so its controller state carries forward. To inspect a different result in the study files, replace the file and delta arguments with `--results results/behaviour --history 101 --arm entry-whole`. Other endpoint names appear in [the audit](summary.txt).

## Data dictionary

* `sources-S.txt` gives teacher attempts by history S. Each row covers the same 128 sampled training failures in that history. IDs 0–9 denote the other five histories' refits in A then B order. IDs 10–905 denote the earlier local configurations. The family numbers 0–5 follow the bit order of the [earlier inventory](../accumulate/README.md). A teacher proof reaching the call limit is unresolved.
* `patches-S.txt` records the source, training sample index and cell/action pairs of each successful re-execution. Multiple teachers can yield the same patch on the same root. Support counts distinct training roots. A minimum number of edits to reproduce recorded moves in the teacher's observed contexts need not be the cheapest way to win.
* `trials-S.txt` gives the training ledger. For the independent paired trials the last field means eligible for selection. For paths it means accepted. IDs denote donor or proposal indices in order tests, patch sizes for transfer, and reset cell for pruning. For whole-first, the first seven are A+B, H+A+B, A+B+H, H, A, B and generation 100. A single cell projection can behave identically to its parent. Whole paths use the original training order as the reference. The same 493 single edits include resets and possible repetitions. Only the changed cells on existing proof or refutation paths can alter the result. Training rechecks those paths and independently verifies every final endpoint from scratch.
* `tables-S.txt` has positive proposal numbers for accepted transitions and zero for the endpoint. The last field is a sparse representation against A+B. A dash means identical. Actions 0–4 denote entry, H, A, B and generation 100. Actions 5–9 directly use the five existing specialist moves and controller identities.
* `audit-S.txt` compares each plan on each fresh panel against entry, A+B, generation 100 and its previous accepted table. The columns from `historic896` through `composition` classify gains relative to entry. Composition overlaps recovery or discovery. `kept100` counts the full intersection with generation 100 and `added100` its part missing from entry. Endpoint rows following a path have zero final transition by construction. The audit computes streaks on positive steps alone.
* `clusters.txt` pools equal vectors of per-board counts across six histories within a panel. All 24 endpoints remain paired. `match-*.txt` reports direct wins, draws, losses, decisions and total thread CPU in microseconds. The match streams do not enter the selection process.
