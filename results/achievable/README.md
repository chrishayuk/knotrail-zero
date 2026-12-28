# CAPABILITY · Can Zero predict what it can finish?

**The forecasts helped allocate rollouts. They made little difference to direct play.** With all five specialists frozen, the primary search-free controller won 1,443 complete strategies against 1,439 at entry. Across 4,800 unseen boards and six training histories, it gained eight guarantees and lost four. Resampling by board gave a 95% interval of −3 to +11 for the net change. Four histories never promoted an execution correction. History 103 supplied the entire net increase.

[Interactive results](explorer.html) · [Protocol](protocol.md) · [Freeze](freeze.sha256) · [Aggregate report](summary.txt) · [Draw ledger](draws.txt) · [Code](../../src/bin/zero/retain/consolidate/investigate/capability/specialise/select/evaluate/general/continuation/adversary/achievable)

## What the selector learned

Each of six historical banks supplied 32 new disagreements per update for 1,000 updates. The controllers saw the same 192,000 menus, with 415,020 distinct proposals within them. The execution correction led the common stream. The other predictors are comparisons on that experience. Only the selector changed. The one-pass uniform rule from ADVERSARY was the entry player. The original comparator was the historical generation-100 selector.

| Estimate | Training feedback after forcing the proposal | External reference |
|---|---|---|
| Game | A win with unrestricted MCTS-64 for both sides | Unrestricted solver win |
| Portfolio | At least one of six tried continuations defeated every defence | Some sequence of switches can defeat every defence |
| Execution | Entry controller, with updated owner, defeated every defence | Complete verification with the same controller |
| Coverage risk | Portfolio failure on unrestricted self-play wins | Bank failure among theoretically winning proposals |
| Simple | Same execution outcome, restricted features | Execution |

The six tried continuations comprise the entry controller and each of the five fixed policies. They provide a lower bound on available wins. A failed portfolio can still admit a winning combination. Training censored 22,029 portfolio and 9,713 execution labels after incomplete checks. No external solver or perfect switching labels entered a fit. Details and budgets are in the [protocol](protocol.md).

### Board difficulty and move selection

On the eight new panels, 22,008 proposed moves came from disagreements at the starting board. The unrestricted solver found 13,821 winning moves. The frozen bank could force 1,810, and entry could execute 885. Every game label resolved. Forced-win boards are a selected population. These frequencies do not estimate ordinary play.

| Estimate and target | Positive outcomes | Mean prediction | AUC | Correct ordering within a board | Brier error |
|---|---:|---:|---:|---:|---:|
| Game | 62.80% | 42.18% | 0.520 | 51.79% of 5,675 pairs | 0.28380 |
| Portfolio against bank | 8.22% | 10.41% | 0.649 | 52.52% of 952 | 0.08018 |
| Execution | 4.02% | 9.53% | 0.670 | 54.84% of 516 | 0.04865 |
| Simple against execution | 4.02% | 13.36% | 0.666 | 53.29% of 516 | 0.04972 |

AUC pools positive and negative proposals within a history and panel, including pairs from different boards. The within-board column counts only pairs with opposite outcomes on the same board. Both give half credit for ties. Prediction quality across positions overstated the evidence for making a better choice on the current one. The execution forecast was also overconfident about success. Even a constant equal to the observed 4.02% frequency would have Brier error 0.03860. That constant uses the examination frequency and is a calibration diagnostic.

Among the 552 comparisons where **both** moves were theoretically winning and **only one** was bank-achievable, portfolio and game predictions each ordered 55.62% correctly. Among 142 pairs with both proposals bank-achievable but only one executable by entry, the execution forecast ordered 56.34% correctly. The within-board samples are small even with 28,800 history–board evaluations.

A [post-hoc paired analysis](ranking.txt) resampled all eight examination panels as whole units. Execution ordered 54.84% of same-board comparisons correctly (95% panel interval 50.89–58.65%). It beat the simple predictor by 1.55 percentage points (−2.49 to +4.90). Three of eight panels fell below 50%. On the 142 pairs where both proposals were achievable by the bank, the execution interval was 49.62–63.33%. With only eight panels and multiple comparisons these intervals are descriptive. Reproduce them with `python3 scripts/achievable-ranking.py`. It enumerates all possible resamples, counting orderings by multiplicity.

## What happened in play

Each guarantee requires winning against every legal reply. Direct proofs agreed with an independent reverse traversal. The entering controller won 1,439 of 3,232 bank-achievable cases. It missed 1,793, including 1,406 (78.4%) whose first move still permitted a bank win. Each count is a history–board pair, with the same board evaluated in all six histories.

| Direct method | Won | Retained from original 1,403 | Gained vs entry | Lost vs entry | Score vs MCTS-100 |
|---|---:|---:|---:|---:|---:|
| Entry | 1,439 | 1,124 | 0 | 0 | 39.14% |
| Game correction | 1,445 | 1,123 | 17 | 11 | 39.10% |
| Portfolio correction | 1,440 | 1,118 | 9 | 8 | 39.10% |
| **Execution correction** | **1,443** | **1,121** | **8** | **4** | **39.12%** |
| Simple correction | 1,439 | 1,124 | 0 | 0 | 39.14% |
| Execution, ungated gain 4 | 1,449 | 1,081 | 72 | 62 | 39.08% |

Execution reached **44.65% of available guarantees and retained 79.90% of original wins**. None of the eight draws passed both 55% and 90%. Retention of the much later entry player was 99.72%. This distinction matters when a historical regression predates training. Execution totals were 1,440, 1,440, 1,443 and 1,443 at the four checkpoints. The ungated correction had far more turnover. No research variant replaces the shipped selector.

The ordinary matches used all 2,401 ordered four-move openings, both colours and five opponent streams. Each method played 144,060 games. Adding the primary correction raised mean decision CPU from 6.00 to 6.96 µs. The direct and guided controls together played 1,728,720 games.

### What repairing one decision can do

| At the first bank exit on one refuting line | Cases | Some proposal allowed entry to finish locally | Some proposal restored the entire root |
|---|---:|---:|---:|
| First decision | 387 | 152 | 152 |
| Later decision | 1,406 | 1,214 | 341 |
| Total | 1,793 | 1,366 | 493 |

Even with hindsight identifying the site, taking the highest execution forecast there restored just 162 complete guarantees. The game forecast restored 185. The first exit is selected precisely because entry failed there. This biases the sample against predictors that usually agree with entry. It cannot establish a general benefit from reversing their decisions.

## What did help

In a matched pilot of 49,152 disagreements, spending 24,576 rollouts on the most uncertain execution forecasts scored 43.52%, compared with 43.16% at random. In whole games, fixed thresholds produced 41.91% against 41.34% with random allocation and 41.80% with the prior pilot. The rollout counts differed. A separate [equal-budget study](../rollout-budget/README.md) tests that result on new streams.

An isolated sixth column increased the diagnostic perfect-switching ceiling. Ordinary distillation produced 6,490 available wins, a complementary column 7,188, and a random-target column 5,778. The complementary column won only 194 positions alone, yet opened 3,956 additional complete strategies under ideal switching. Of those, 3,809 required composition. The complementary column added 698 more than ordinary distillation (paired board interval +605 to +792). Even random diversity offered substantial extra choice. This is a search-based upper bound under the expanded repertoire. The [separate deployment test](../realise/README.md) asks what a practical selector can realise.

## Reproduction

Run `python3 scripts/achievable-audit.py` for the aggregate report. To reconstruct the fit and ordinary games in unused directories, run `scripts/achievable.sh` with the [local historical inputs](../archival/README.md). Only `--fresh` draws new independent panels. The eight stream keys here are spent. The aggregate audit reads no examination positions. Earlier source versions used at freeze time live under the later studies' previous directories. The mask digest and local training identities are recorded in [exclusions.sha256](exclusions.sha256).

### Offline inspection and verification

Open [the offline viewer](explorer.html) locally. Select a history and panel to compare the proposal funnel, execution ranking and turnover in guarantees. The final control separates a failure on the first decision from a later one. Rebuild the page with `python3 scripts/achievable-view.py`. The viewer derives its figures from the aggregate tables in this directory and contains no examination boards.

After restoring the inactive histories and their build inputs as described in [the archive guide](../archival/README.md), the following commands reconstruct this study and the subsequent experimental fits. Use the checkout containing this report to run them. Choose an unused restoration path and a separate unused recheck path.

```sh
dest=work/archives/new-restoration
scripts/achievable-recheck.sh "$dest"
scripts/handoff-recheck.sh work/archives/new-followup "$dest/recheck/zero"
```

The first command builds the Rust study on the archived baseline using its vendored dependencies. The second uses the current release build, requiring the locked dependencies in the local Cargo cache, and the first command's regenerated inputs. It reconstructs spent root exclusions, refits the additional columns, compares the local and historical thresholds and checks both prospective refits. Only old draw keys and counts are needed for exclusions. No fresh population is drawn. To check the original local work directories independently run `python3 scripts/achievable-separation.py`. This audit reads recorded roots and the successive masks, confirms the six historical board populations were excluded, and verifies the increments against the draw ledgers. It does not check transient simulation positions or all descendants.

### Verification record · 28 December 2026

The starting revision was `9cfbc75`. A clean export of `27d2cf8` passed formatting, offline release Clippy with warnings denied and 109 tests (Rust 1.98.0). With no work directories present, all seven aggregate reports and the offline viewer regenerated byte for byte. The viewer was exercised in headless Chromium offline at 375 and 1,200 pixels across 378 filter combinations including reset. The 71 route files with zero weights preserve the serializer's empty second line, which Git flags as a blank line at EOF. Trimming it would change their frozen digests.

The main fit reproduced separately from the [restored archive](../archival/README.md). Starting with the retained inputs matching those hashes, three threads reproduced the subsequent training runs originally performed with six. The 52 checksums cover the initial 19 inputs and the 33 later masks and root files. The three later comparisons matched 30, 12 and 132 fit files respectively. This checks deterministic reconstruction. The separate A and B samples in [007D](../handoff-replica/README.md) test variation with experience.

During the long replay I added the required link to the historical training boards while Bash still had the original script open. After printing all three successful comparisons, the running shell reread the end of the file and exited with a syntax error. The saved script passed syntax checking. An independent hash comparison matched all 213 scratch files including six copies of draw ledgers and keys. The added read-only mode `scripts/handoff-recheck.sh --verify-only PATH` then passed on the complete reconstruction and rejected a deliberately altered threshold in a disposable copy. I removed the verified duplicate tree after those checks. The full training job was not repeated after adding the read-only option.
