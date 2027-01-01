# Counterfactual contribution · proposed experimental requirement

This is a Zero research note for Knotrail Learn and QLM Foundation review. It proposes measurements. It leaves shared APIs and production models unchanged.

## Question

When a computation can influence a decision, how much better is the result than the alternative it would displace? A computation can trigger, offer a different action, receive permission, win arbitration and change a downstream outcome. Record each event separately. Include abstentions and cases where two proposals lead to the same action.

The compulsory baseline is the mean paired gain per computation. Use the same training observations, incumbent, outcome scale, eligible opportunities, execution budget and tie rule. Compare both a fixed intervention count and a policy that can abstain. Freeze all learned thresholds and tie rules before evaluation.

## Minimum replay record

| Group | Fields needed |
|---|---|
| Identity | Game or task, independent history, example, decision point, revision, proposal and checkpoint IDs |
| Alternatives | Frozen incumbent output, all candidate outputs, eligible and authorised IDs, selected and displaced outputs, abstention reason |
| Counterfactual | Intervention type, what remained fixed, continuation policy, paired random draws, evidence horizon, completeness and verification status |
| Provenance | Generating policy and experience ID, shared observations, parent computations, acquisition history and qualification population |
| Consequence | Paired outcomes, units and sign, gross gains and losses, action or distribution change, original capability ID where tracked |
| Resources | Incremental observations, executions, simulations, resident storage and CPU time, with measurement boundary and missing values explicit |

Measure both the comparison with all proposals disabled and the comparison with just the selected proposal disabled, rerunning arbitration among the remaining proposals. The fallback can itself be a challenger. Report the effect on permission separately from ranking approved alternatives. Preserve evidence with unresolved consequences and exclude it from verified counts.

Use one position or context as the sampling unit for multiple proposals. Group paired seats by opening. Keep variation over independently learned histories separate from within-history uncertainty. Record dependencies even when they agree. Replay an identical proposal under a second ID as a negative control. Giving it another name should add no evidence. Estimate any benefit of real agreement on held-out, distinct situations after controlling for proposal identity and strength. Shared ancestry alone cannot prove correlation.

## Examples

In [Zero XV](../xv/README.md), 102-add-356 in stream A at 32 observations scored 0.611328125 compared with 0.810546875 for the incumbent. The mean change was −0.19921875 game points. These are paired, weighted continuation scores. They are distinct from exact endgame results. The XV per-term correction and the raw paired mean tied on both primary totals. Any more complex mechanism should justify its cost against this baseline.

For language, score the same observed token with both frozen distributions at the same prefix. Report log2(p_challenger / p_incumbent) in bits, positive for improvement. Use stable log probabilities, log the treatment of zero probability, and retain comparisons where the top token never changes.

On a future held-out language replay, report mean bits per token, the triggered subset, unchanged-argmax cases, helpful and harmful tails, and paired uncertainty clustered by story. Keep the tokenizer, checkpoint, evaluation mode and prefix fixed. A free-running generation comparison changes the future evidence and answers a separate question.
