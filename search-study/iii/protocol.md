# Autonomous intelligence · protocol · 29 December 2026

Start 19:26 UTC on fa57fbe. End by 22:26 UTC. Championship II 61b2781
is the production reference. No production writes. Use one low priority
CPU process at a time for long runs. At most one additional worker for
verification. No GPU. Yield under competing load. Leave the reserve
unchanged. Use only identity keys from the existing exclusion generator.
No solver answers, opponent weights, privileged scorers or test rewards
in discovery, training or candidate selection.

## Allocation

Use deterministic prefixes of the frozen Guidance search. Reuse the first
100 simulations when extending. Features available by simulation 100 only.
Fit on terminal self-play results of intervening on the first action, keeping
the subsequent policy and random stream paired. Different actions can
converge to the same outcome. A tie carries zero signed benefit. Compare
predictions about *changes* with predictions about *improvements*. Use a
separate validation history. Test allocation on disjoint opening families and
the familiar 6,705 position assessment only after the model is fixed.
Primary work comparison spends exactly 100N + 900K simulations by continuing
K boards, with K/N close to 732/6705. Compare the earlier instability
heuristic, random, even distribution and learned rankings. Report actual
CPU separately. Primary fresh outcome is paired terminal utility difference
versus even distribution, with uncertainty by opening family. The fixed
100 and 1,000 anchors are outside this matched budget.

## Composition and revision

Discover predicates over previously acquired incidence and cell sets and
generic set operations. Learn selection from autonomous continuation
experience. No added tactical classifier, predefined strategy or Direct
search. Compare with the unchanged player. Measure transfer on separate
histories. Measure signed and positive-only admission, private removals
and later context effects. Compare libraries with and without execution
sharing on identical requirements. Keep successful and failed fits.

## Safeguards

Fresh opening families are split by six-ply position modulo reflection.
Disallow transpositions at measured roots across splits. Disclose if other
trajectories intersect. Validation can select a candidate. Qualification
cannot. Count complete wins only if every legal response was covered.
Report ambiguous cases separately. A change with zero observed losses
does not prove preservation. Generalisation claims require independent
evaluation. Prioritise mechanisms and replication over running a large
championship. Resource limits and exploratory adaptations go in the report.

## Additional comparison requested before launch · 19:31 UTC

Use clock families (independent of learning), both colours, same starts
and frozen external ARENA Guided. One sequential worker, resumable paired
blocks. Mechanism controls form a 2×2 within ordered search. With policy
keep Championship II's root mixture, eligibility, and learned interior
prior. Without it give all legal moves a uniform prior with no filtering.
Without evaluation replace nonterminal child predictions with zero and
keep the environment's terminal results. Retain the native one-step
expansion, backup and transpositions. The separate conventional arm
uses UCT with random rollouts. Championship I uses its original ordered
model without Zero III. Both releases run their original decision code.

Target 96 pairs each for matched 16 and 100 simulations and 25 ms.
The high-cost primary contrast is Championship II less conventional at
one CPU second per move. Target 24 paired openings, block by opening,
extend to 32 only if time permits. One-second games here are a pilot.
Stop at complete common openings by 22:12 UTC if load requires it.
Only schedule limits may affect sample size. Use identical process CPU
accounting with within-seat overrun carry and report actual usage. Audit
the one-second result against parity and the paired control difference.
The difference covers the whole algorithm, so use the factorial contrasts
to isolate policy and evaluation. No selection for deployment.

Separately evaluate all 1,024 recorded Championship II Direct games from
ply six. Use external WDL only in this post-match audit. Check inter-ply
consistency and replay both policies on both seats' boards. Separate the
first downgrade from the last crossing into a loss that was never returned.
