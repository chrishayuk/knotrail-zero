# REPRESENT · How to reproduce the diagnostic

The [primary comparison](protocol.md) and opening identities were fixed in `1976fbb`. The table structures, hashes and [additional checks](secondary.md) were fixed in `c45a1bb`. All contestants were locked at commit `94ac15f` before the external exam. The per-source interventions beyond the hub and the global interruption are exploratory.

## Isolation and evidence

Start with the [privileged study](../privileged/README.md) in a clean checkout with its local assets. [Preparation](../../scripts/represent_data.py) verifies the earlier solver labels and removes all boards where the optimal set contains every legal action. Every new learner gets identical zero-based move strings and the same acceptable-action mask, including the reflected copies. The 3,072 games provide 35,691 consequential occurrences and 71,382 oriented examples. Training sees no score for choosing among equally optimal moves. Solver-labelled examples, diagnostic scores and neural weights stay in ignored scratch space. The original 256-start reserve is unused.

All new architectures have access to current-player stones, opponent stones and legal landing cells. No search, external policy scores, game-specific tactics or outcomes of played matches are available at inference. No competitive model reads these files. The two earlier 576-slot players are unchanged reference diagnostics. The visit player uses self-play targets. The earlier exact fit includes zero-loss boards, which affect the scale relative to regularisation.

## The table learner

The [Rust executable](../../examples/represent.rs) uses Zero's Connect Four rules. This is a standalone architecture diagnostic. It does not publish a Knotrail revision.

For each move, translate the board to its landing cell. The first 143 inputs are four possible cell states (empty, mine, theirs, outside), at offsets from −6 to +6 horizontally and −5 to +5 vertically. The next 143 are binary legal-landing indicators at those offsets. A table reads four distinct inputs. Concatenating the four two-bit codes addresses one of 256 float32 scores. Add the scores in construction order and choose the greatest legal sum, with leftmost ties.

For each board, average half the squared positive part of one minus the optimal score plus the inferior score over every optimal–inferior pair. Sum over boards. Learn one table per round. For each action accumulate the negative gradient and active diagonal curvature. Greedily choose four inputs by maximising the sum over resulting bins of squared gradient sum divided by curvature sum plus one. Use a fresh contiguous sample of up to 6,144 actions per round after shuffling boards once. Fit scores on the full stream, using 0.3 times each bin's gradient sum divided by its curvature sum plus eight. This is a greedy approximation. The achieved simultaneous decision count is a constructive lower bound.

| Variant | Allowed inputs and scoring |
|---|---|
| Additive | Pick the four strongest marginal observations. Store the average of four independent single-input updates in the same dense format. |
| Local | Jointly fit the four inputs, restricted to offsets of at most three on each axis. |
| Whole | Jointly fit the four inputs from every offset. |
| Separated | Require the second observation to differ from the first by at least four on one axis. |
| Recursive | Allow earlier tables as inputs. Map each score to four bins split at −0.025, 0 and +0.025. Zero belongs to the third bin. The learner chooses which outputs to use. |
| Short | Stop the recursive player after its first 64 tables. |
| Columns | Train separate whole-board tables in a round-robin by column. Use up to 32,768 sampled actions because each update sees only one column's derivatives. Each column uses 36 or 37 tables. |

The local, whole, separated and recursive players each use 256 tables, 1,024 input references and 65,536 score slots. The raw storage comparison counts four uint16 references and 256 float32 scores per table. It excludes the common interpreter, Rust allocation overhead and working state. The short player loads the full file for the test but needs only its first 64 records. Column specialisation matches total storage and reduces active computation, so it cannot isolate the effect of sharing alone. Discovery costs differ with the number of eligible inputs. We report actual processor time separately.

## Measuring capacity and reuse

[Capacity](capacity.csv) counts the original and reflected copies. An optimal decision can be tied with an inferior one and still win the tie-break. Strict optimal means some best move strictly beats all inferior moves. Strict set means every optimal move does. The last count requires an optimal choice in both orientations, which can be different optimal moves. Scale experiments use the first 32, 128, 512 or 1,024 games in each of the three streams. All tables are learned from scratch for each size.

For the secondary [joint refit](refit.csv), hold every address fixed, including intermediate codes. Sweep 16 times over 256 tables. Add a half squared weight penalty of 0.00001 to the mean ranking objective. Bound curvature by twice the weighted degree of each action, which bounds the squared change in every pair difference even across hinge crossings. The Rust implementation verifies a nonincreasing penalised objective. It stores a second readout for the diagnostic. The recursive readout needs the old symbols as well, so these fits are outside the matched comparison. There is no optimality claim.

The [structural audit](../../scripts/represent_structure.py) verifies input bounds, acyclicity, reader counts and exact archive reconstruction. A per-table tag selects raw scores, a nonzero mask or shared four-entry blocks. [Graph reduction](../../scripts/represent_reduce.py) separately tries all 24 input orders per table, collapses constant branches and merges identical subtrees. It checks the float bits at all 256 addresses, including never-visited addresses. The resulting average read count assumes uniform addresses. The dense implementation is the one timed. The [second interpreter](../../scripts/represent_audit.py) reconstructs the archived tables and checks agreement with the Rust player on every 19th training occurrence.

Each [link intervention](../../scripts/represent_links.py) forces one earlier output to emit the code for zero to all its readers while preserving its numerical contribution. Recompute the entire subsequent graph. The hub was chosen by the most direct readers, with ties broken by earliest ID. We count a benefit for the original signal when its removal damages an optimal decision, a harm for the reverse and neither for another equally good move. These effects overlap. A destructive intervention can put the reader outside its learned domain. Rank correlations are descriptive across dependent outputs. The sensitivity check excludes the first 16 tables.

## Neural control and assessment

The [neural control](../../neural/represent_control.py) consumes the same file. A 3×3 convolution followed by three residual blocks uses 32 channels and a final 1×1 convolution. Read the score at each landing cell. The neural learner uses the same mean per-board pair loss, AdamW, batch size 512 and a cosine schedule from 0.002 to 0.00007 over 24 epochs. There are three independent initialisations. No privileged target is provided for any intermediate layer. This tests sufficiency of the evidence for a different inductive bias. Optimisation, training compute and parameter types differ. [Costs](cost.csv) use a single board at a time on 2,048 training positions, excluding move-string parsing and precomputing the neural input planes. Python and Rust runtimes differ. The neural payload counts raw tensors including batch-normalisation state.

[Examination](../../neural/represent_exam.py) verifies frozen files before reading external outcomes. Each entrant plays the same 512 openings with both colours against the published ARENA weights. Each draw earns half a point. The [independent grid referee](../../scripts/represent_report.py) checks the games and repeated ARENA decisions. Point intervals use 1.96 sample standard errors over opening pairs. For a difference subtract scores within each pair first. The clean subset excludes any opening with a later training board in any of its four games between a tested player and the whole-board baseline against ARENA. This subset depends on play. Intervals describe variation across openings for fixed players. Only the full primary comparison was declared confirmatory.

The previous 7,739 held-out boards include 3,581 consequential ones. They have already been examined in earlier studies. The public benchmark consists of 6,705 consequential cases. For an additional fresh sample, replay each entrant on ARENA's turns from the recursive player's matches, excluding training boards up to reflection and transposition. Count each move prefix once. Positions can share a board or belong to the same game. These outcomes measure transfer to the resulting distribution. They cannot establish playing strength on their own.

## Separate score-refit comparison

The exploratory follow-up was specified at 53dc8d2 after examining the main results. The additional local readout was frozen at 80c1f9f. The [follow-up referee](../../neural/represent_extra.py) verifies 3,584 games and measures differences within its own 256 pairs. These starts are separate from both the main 512 and the original sealed reserve. The local refit's position scores reuse the existing panels. Neither study feeds any external label or opponent output to competitive training.

## Local run

With the previous study reproduced, use the repository root. The script rebuilds the models and verifies their hashes. Hardware, PyTorch and BLAS differences can affect floating-point reproducibility. Timings are machine observations and a rerun prints new measurements separately.

```sh
shasum -a 256 -c results/represent/freeze.sha256
cargo test --release --offline --locked --example represent
PYTHONPATH=neural:scripts python3 scripts/test_represent.py
scripts/represent-study.sh
```
