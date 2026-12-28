# Reproducing INTERFERE

From the repository root, the aggregate audit and offline explorer need Python 3.11 or later. Both work without the old training directories.

```sh
python3 scripts/interfere-audit.py
python3 scripts/interfere-view.py
```

Open [explorer.html](explorer.html) locally. Each example shows one pair of training boards where changing just the marked decision can break the winning continuation. Where a proposal has several strong conflicts the viewer displays the lowest numbered conflicting address and the first pair at it. Gold is the player to move. The landing ring indicates the action of the winning policy under test. It does not assert uniqueness or game-theoretic value.

## Executing a rule

The existing portable bank and one rule file suffice for search-free play. From the repository root, this example selects column 4 and leaves owner 1 in control. Columns are one-based. Each supplied reply follows a model action, preserving controller state.

```sh
cargo build --release --locked --bin zero
target/release/zero select --stage continue-adv-cap-acc-inter-move \
  --file results/accumulate/players/101.zero \
  --rules results/interfere/rules/101-lock10.txt --start 4443 --replies 5
```

Each rule file starts with `exceptions-v1`. Subsequent lines begin with the address and then a tree in preorder. Values 0 through 9 select [existing actions](../behaviour/reproduction.md). Value 10 delegates to A+B. Larger values encode feature number plus 11 followed by the absent and present branches. Features below 6 identify the incoming owner including no prior owner. Codes from 32 encode the supporter mask at each specialist's choice. Codes from 256 encode template, specialist and perspective. Only the first specialist in each agreeing set needs to supply its choice's activations.

## Rebuilding the experiment

Use the [retained historical inputs](../behaviour/reproduction.md), including the prior 7,089,170-root mask, the teacher boards, earlier models and the [original patches](../behaviour/patches-101.txt). Use unused directories for every replay.

```sh
WORK=work/interfere-check OUT=results/interfere-check bash scripts/interfere.sh
```

The script replays the original proposals and interventions, computes the fixed-parent combination bound, fits both paths and checks the 768 original sample identities. It compares training evidence and learned rules byte for byte. With `--fit-only` it stops there. The full run rebuilds the mask, verifies its digest, replays the registered four panels and checks all qualification files before playing the three match streams. CPU timings vary. The optional `--fresh` pilot repeats the original exclusion design. Future sealed experiments must first exclude the 2,400 boards spent here too, bringing the recorded root count to 7,096,370. The exclusion guarantee covers recorded starting positions up to reflection. Intermediate descendants can recur.

The [freeze](freeze.sha256) precedes the qualification draws. A later command added a separate check on the original training sample only. The [qualification source](previous/qualification/interfere.rs) is retained for digest verification. The sample check rebuilt the original bank from its components, checked the portable bank's moves and owner identities, verified each specialist against its dictionary and reproduced the six fitted sample totals. No weights, rules or qualification streams changed.

## Reading the evidence

* `map-S.txt` records each original proposal's changes, strong conflicts and interventions. `fixed-S.txt` evaluates the same proposal independently from A+B. `oracle-S.txt` gives the number of possible undamaged combinations after pruning, the best gain and the sparse table that achieved it. The search checks only the recorded writes, including all mutually consistent subsets. For assignments that conflict it examines both orders for pairs of damaging proposals. An exact optimum over arbitrary rewrites is outside that scope.
* `trace-S.txt.xz` contains three consecutive space-delimited tables. Each starts with one header. The first maps relevant node IDs to the two training bitboards, incoming owner and routing address. Each row of the second gives a proposal, root, old and new win flags and all distinct changed node IDs seen in either proof or refutation, formatted as `node.before.after`. Each action is six times the zero-based column plus the controller index, with 5 for no owner. The third gives one first-divergence intervention per changed guarantee. Depth starts at one. The last two flags indicate that a one-decision replacement broke the winning policy or rescued the losing one. The raw training logs have [digests](scratch.sha256). The compressed files retain every referenced node.
* `labels-S.txt` gives batch, local training index and the proposal supplying a demonstration. `fit-S.txt` and `lock-S.txt` record training outcomes, previous-parent gains and losses, acceptance and structure sizes. Previous-parent statistics on the depth and vote controls use the last accepted basic parent, with no publication. `sample-S.txt` links the earlier sampled failure indices to the verified results of six models.
* `audit-S.txt` stores qualification counts by method and panel. Acquisition and loss are measured separately against A+B and entry. The inventory covers the older 896 configurations, ten external refits, earlier accepted tables, all saved behaviour-study plans, and component players. Composition is measured against entry, H, A, B, generation 100 and the five individual specialists. Transition counts for proposed updates compare to the previous training-accepted player. `clusters.txt` preserves within-board pairing for uncertainty estimates without storing qualification boards. The [summary](summary.txt) includes all histories, paths, comparisons and costs.
