# ACCUMULATE · Which gains can one player keep?

**A single fixed rule combined both refits without any observed loss of entry wins.** It kept 1,473 and gained 23 on the original panels, then kept 728 and gained 13 on four new panels. The primary learned rule gained ten and lost five on the new panels after 500 proposals. No history passed ten successive lossless acquisitions. The one-pass selector remains the default.

[Protocol](protocol.md) · [Audited results](summary.txt) · [Qualification freeze](freeze.sha256) · [Portable players](players/) · [Parent study](../handoff-replica/README.md)

## What fits together

A guarantee means a direct player wins against **every legal defence** from a given board. Each count identifies a board and its training history together. The same board can contribute in several histories. Six histories each supplied their own five frozen specialists, entry selector and three optional sixth columns with learned gates. H is the historical rule. A and B are the two refits. All their weights and thresholds stayed fixed.

A+B gives A first refusal at each decision, then B, then entry. H+A+B gives H first refusal. Both preserve the next controller as well as the move. These are fixed priority rules over learned gates. No board lookup, solver, search or knowledge of future outcomes is available during play.

| Controller | Replay wins | Added / lost | Fresh wins | Added / lost | Fresh generation-100 wins kept, of 675 |
|---|---:|---:|---:|---:|---:|
| Entry | 1,473 | — | 728 | — | 572 |
| H | 1,495 | 30 / 8 | 741 | 20 / 7 | 570 |
| A | 1,488 | 15 / 0 | 734 | 6 / 0 | 573 |
| B | 1,483 | 10 / 0 | 736 | 8 / 0 | 574 |
| A+B | 1,496 | 23 / 0 | 741 | 13 / 0 | 575 |
| H+A+B | 1,501 | 36 / 8 | 743 | 22 / 7 | 571 |
| Union of entry, H, A and B | 1,509 | 36 / 0 | 750 | 22 / 0 | — |

The union is a target. No tested player covered it. Both refits separately won **all eight** entry wins lost by H in replay and **all seven** on the fresh draws. H+A+B still lost them. A+B covered every gain of either refit on both populations. Its fresh net gain of 13 had a paired 95% board interval of +7 to +20. The fresh gain of H+A+B was 15, interval +5 to +25. Both comparisons were secondary.

On replay, A and B shared two gains, both also won by H. H alone added 13, A alone two, B alone four, H with A alone 11 and H with B alone four. On fresh panels A and B shared one gain. A+B recovered just one of 225 missing generation-100 guarantees on replay and three of 103 on the fresh panels. It finished at 575/675 (85.2%) on the latter, short of 90%. Six of the 13 fresh gains lay outside the original five-specialist switching oracle. The added columns expand the repertoire, so the original oracle cannot serve as a ceiling for these players.

## Which wins were genuinely new?

We checked the 36 retrospective gains against **896 saved player configurations per matching history**. Of these gains, 35 had been won before. Only one was unseen in this inventory, shared by H and A in history 2. Of A+B's 23 gains, 22 had prior matches. Only one of all 36 belonged to the generation-100 baseline. This distinction changes the interpretation of acquisition. Most of the new wins relative to entry were recoveries somewhere in the longer history.

The inventory covers these gains only. It includes every saved wake step to 500, periodic slow, fast, pre and merged policies, five teachers, earlier selectors and continuation rules, challenger experiments, execution predictors and nine sixth-column alternatives. Checkpoints can be identical. A past individual policy can be outside the current set of five. The result does not establish novelty across unmeasured players or on the new panels.

Each `inventory-*.txt` counts wins by checkpoint. In `origin-*.txt`, the bits of `earlier_families` are 1 for individual policies, 2 for teachers, 4 for earlier selection and adversary rules, 8 for continuation, 16 for five-way capability routes and 32 for other sixth-column variants. Families overlap. The first five covered 31 gains and the sixth covered 24. The first pass stopped while reading an imitation rule with two feature vectors. The corrected replay used its pairwise decision function and reproduced all 33 replay tables and the entire exclusion mask byte for byte before the completed inventory was used.

## What happened over repeated revisions?

The two learners started from entry and received the same ordered 500 proposed changes per history. The internal set contained 18,352 historical teacher examples across the histories, enriched for strategies a specialist could already finish. Strict required at least one new training guarantee and no lost one. Free required a positive net gain. Neither trained on independent solver answers. Proposals include whole rules, individual routing edits, repetitions and no-ops. The comparison matches proposal counts and experience, with no guarantee of equal CPU.

| Proposal | Strict replay + / − | Free replay + / − | Strict fresh + / − | Free fresh + / − |
|---|---:|---:|---:|---:|
| 10 | 13 / 0 | 31 / 6 | 9 / 0 | 19 / 6 |
| 100 | 13 / 3 | 34 / 15 | 9 / 2 | 25 / 14 |
| 500 | 15 / 12 | 43 / 36 | 10 / 5 | 30 / 24 |

* **Primary result.** Strict finished at 733, up five from entry, paired 95% interval −2 to +13. Free finished at 734, up six, interval −8 to +20. The difference of −1 had interval −13 to +11. Strict reduced turnover. Neither net gain is clear. Strict recovered two historical generation-100 wins and free recovered eight. They won one and 13 cases respectively outside the fresh union.
* **Accepted changes.** Training totals rose from 15,597 to 15,661 under strict (43 acceptances, zero training losses) and 15,712 under free (58 acceptances). Strict accepted 3–12 changes per history. Only two histories accepted at least ten. Across all accepted transitions, the longest run with a fresh gain and zero losses at every step was one in either arm, versus two on replay. An unchanged result breaks the streak. The 100 and 500 checks are proposal budgets. Sustained acquisition over 10, 100 or 500 accepted revisions remains open.
* **Exploratory breakdown.** The five accepted whole-rule changes under strict yielded nine fresh gains with no losses. The 38 cell edits improved training by 41 while producing one fresh gain, five losses and 32 unchanged transitions. Under free, six whole changes gave 19/6 and 52 cell edits gave 13/20. These are changes from one accepted table to the next. Whole rules were proposed first. Order, available opportunities and granularity are confounded. A matched comparison should vary proposal order and test whole-rule alternatives throughout training.

## Playing strength and cost

Each method played 144,060 games against conventional MCTS with 100 simulations per move. Five matched opponent streams covered all 2,401 four-move sequences in both colours across six histories. A draw counts half. These fresh streams differ from the parent study. Timings are mean thread CPU under concurrent machine load.

| Controller | Score | µs per decision |
|---|---:|---:|
| Entry | 39.20% | 4.80 |
| H, separate implementation | 40.22% | 11.31 |
| H, shared implementation | 40.22% | 9.16 |
| A | 39.75% | 9.06 |
| B | 39.91% | 9.10 |
| A+B | 40.22% | 9.02 |
| H+A+B | 40.36% | 9.03 |
| Strict 500 | 39.97% | 9.02 |
| Free 500 | 40.20% | 8.99 |

A+B gained 1.02 percentage points for about 1.88 times entry CPU. It took an extra proposal on 5,970 of 1,253,992 decisions. Shared scoring evaluates active columns even if the priority rule ignores one. H's two implementations agreed on results, call counts and extra moves in each stream and history. No equal-time advantage was tested.

Each history shares one template dictionary. Each routing plan adds 1,248 bytes. The active additional columns, gates and their containers account for 168–61,608 more bytes per history. The [six portable files](portable.txt) include the underlying bank and all four plans in 63,668–203,436 bytes each. Export checked exact text round trips and 110,592 decisions across histories, plans, boards and incoming controllers.

## Verification and reproduction

Eight spent panels of 600 boards reproduced the original joint counts. After freezing the fitted plans we drew [four new panels](sealed-draws.txt) of 600, excluding 7,089,170 prior recorded roots up to reflection. This protects recorded roots, with no claim about every transient descendant. The new panels are now spent. Independent assessment checked both traversal orders, compared shared actions and controller identities to their parent implementations and assessed every accepted plan. Training rechecked affected proofs and counterexamples and recomputed all roots at the three checkpoints. The audit bootstraps boards within each panel 4,000 times, keeping all six histories together. Intervals describe board variation conditional on these histories. They do not account for model selection or multiplicity.

From the repository root, run the aggregate checks without the historical workloads.

```sh
python3 scripts/accumulate-audit.py
shasum -a 256 -c results/accumulate/players.sha256
```

To play from a portable file, use one-based columns. The first call below recommends 3. Adding `--replies 5` replays the player's move, carries its controller forward, applies the opponent's 5 and returns 4. The other arms are `hab`, `strict` and `free`.

```sh
cargo build --release --locked --bin zero
target/release/zero select --stage continue-adv-cap-acc-move \
  --file results/accumulate/players/101.zero --arm ab --start 4443
```

For full reproduction use the [retained inputs and previous stages](../handoff-replica/README.md#reproduction), including `work/handoff-replica`, the historical teacher boards and the 3,486 model files in [inputs.sha256](inputs.sha256). The remaining manifest entry is the mask rebuilt by the replay. Run `bash scripts/accumulate.sh` into unused WORK and OUT paths. The script replays registered streams by default. It checks the plans and exported players against the saved files. CPU times vary. The optional `--fresh` mode repeats the original exclusion design. For a later independent study extend the exclusions to cover these four panels too. The qualification source predates the export command and is preserved under [previous](previous/qualification/accumulate.rs). The order of score columns follows the method rows above in [summary.txt](summary.txt), with the separate H timing control last.
