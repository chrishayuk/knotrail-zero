# Othello Championship I and Connect Four Championship III

**Keep Championship II as the Connect Four reference.** Transferring the consolidation learner improved imitation but failed the playing test. In Othello, the combined player at 100 simulations beat UCT 300 on fresh paired openings. Search-free superiority at that level remains unconfirmed.

These are local qualification pilots. There are 4,520 Othello and 5,896 Connect Four match assignments after excluding 320 deliberate replays. Each pair shares a start, so the game count is not a sample size for an individual comparison. No release, new championship tag or model promotion.

[Design and limits](design.md) · [Reproduction](reproduce.md) · [All main results and CPU](results/standings.csv) · [Paired differences](results/contrasts.csv) · [Prior five-cycle consolidation experiment](../intuition/README.md)

## Othello

The first Direct column uses the frozen local fit with the highest earlier VALUE aggregate (fit 1, 71.41%). The second is the designated matched control (fit 0) used by Guided and Champion. Both are search-free. Consolidated averages the three votes without search. Guided adds a learned root prior, Value adds a newly fitted leaf estimate and Champion uses both. All three search players run 100 simulations. Table entries are scores in percent, draws count half.

|Opponent|Games each|Earlier best|Direct 0|Consolidated|Guided|Value|Champion|
|---|---:|---:|---:|---:|---:|---:|---:|
|Random|48|91.67|97.92|95.83|100|95.83|100|
|UCT 30|96|73.96|73.44|76.04|83.33|74.48|85.94|
|UCT 100|192|68.23|61.98|70.05|75.26|55.21|77.08|
|UCT 300|128|50.00|51.17|52.73|54.69|30.47|64.84|
|UCT 1,000|48|32.29|29.17|29.17|45.83|11.46|38.54|
|UCT 3,000|16|18.75|12.50|28.13|18.75|6.25|15.63|
|UCT 10,000|8|25.00|12.50|25.00|18.75|0|0|
|Alpha-beta 3|64|94.53|92.19|96.88|100|95.31|100|
|Edax level 1|24|29.17|33.33|35.42|29.17|29.17|25.00|
|Edax level 3|24|12.50|8.33|12.50|16.67|4.17|12.50|
|AlphaZero General Direct|24|35.42|50.00|52.08|39.58|37.50|47.92|
|Standard board vs UCT 100|16|53.13|56.25|62.50|68.75|53.13|75.00|

* **Search-free.** Against UCT 100 the three Direct fits scored 61.98%, 68.23% and 69.53%. Against 300 they scored 51.17%, 50.00% and 56.25%. Their 300 mean was 52.47% (paired 95% interval 47.99–56.95). The ensemble gained 0.26 points over that mean [−5.75, +6.27]. The earlier winner is a useful reminder that ranking depends on the panel. [Reference](results/reference.csv) · [100 replicas](results/replicas-100.csv) · [300 replicas](results/replicas-300.csv)
* **Search.** Champion went 82–2–44 (wins–draws–losses) against UCT 300, scoring 64.84% [57.00, 72.69]. It gained 13.67 points over the corresponding Direct arm [4.42, 22.93]. Adding its value estimate to Guided gained 10.16 points [−0.74, 21.05]. That increment remains uncertain. At tenfold simulation odds Guided scored 45.83% [32.75, 58.91]. A tenfold win is unestablished.
* **Time.** At 100 simulations against UCT 100, Champion averaged 590 µs compared with 328 µs for UCT. Under the separate nominal 5 ms clock, Guided scored 58.33%, Champion 45.83% and Value 37.50% over 24 games each. Actual mean per-move CPU was 5.075, 5.060 and 5.000 ms respectively against about 5.000 ms. Batch charging and wide intervals preclude an equal-time victory claim.
* **External opposition.** Edax beat every entrant at both settings. The neural sample is too small to separate the stronger entrants. The short alpha-beta baseline uses only material at its cutoff. Its losses show little about dedicated engines. Elo estimates within this particular field put Champion at +204, Guided +183, Consolidated +143, Direct 0 +104 and Value +29 relative to UCT 100. See [relative ratings](results/ot-elo.csv). They are unsuitable for predicting human ratings.
* **Endgames.** Two independent implementations agreed on all legal choices' win/draw/loss outcomes on 1,024 fresh six-empty boards with at least two choices, including boards where all actions were equivalent. Guided got 1,009 optimal (98.54%), Value 1,008, Champion 998, Direct 0 and Consolidated 903 each. Guided repaired 106 and spoiled zero relative to Direct 0. Consolidated repaired and spoiled 15 each. Earlier six-empty specialists use a different policy and panel. [Exact decisions](results/ot-exam.csv) · [Paired changes](results/ot-optimal.csv)

## Connect Four

The III candidate refits the Othello residual learner from three independent Connect Four streams and averages their outputs. It reuses the championship scorers, creates interaction predicates and consolidates rollout evidence without querying a search tree at Direct inference. The original legal eligibility filters remain. No Othello parameters or solver-trained files enter this player.

|Comparison|Games or decisions per arm|II|III|
|---|---:|---:|---:|
|Direct vs native ARENA Direct|512|33.59%|33.50%|
|Direct vs UCT 100|384|74.87%|73.57%|
|Direct vs four-ply alpha-beta|96|88.54%|88.54%|
|Direct solver corpus|6,705|89.08%|88.84%|
|Guided 100 solver corpus|6,705|91.41%|91.38%|
|100 simulations vs native ARENA 100|48|28.13%|26.04%|
|100 simulations vs Python ARENA 100|8|37.50%|37.50%|
|Native ARENA, 25 ms|24|43.75%|45.83%|
|Native ARENA, 100 ms|12|33.33%|41.67%|
|Native ARENA, one second|4|50.00%|50.00%|

* III Direct beat I Direct with 59.38% but lost to II with 43.55% [40.01, 47.10]. Against native ARENA the paired III minus II difference was −0.10 points [−4.41, +4.21]. I scored 20.90%, the three individual new fits scored 33.98%, 30.47% and 30.76%, and atomic growth scored 32.91%. III cost 56.3 µs against UCT 100 compared to II's 24.8 µs in this implementation.
* III Guided scored 53.13% against I and 52.73% against II [47.05, 58.42] in 128 games each. At 100 simulations against native ARENA, I scored 23.96% and plain UCT 10.42%. Plain UCT scored 45.83%, 50% and 50% on the three clocks. The clocks check feasibility only. They cannot establish a crossover or replace earlier larger championships.
* The native and Python ARENA direct argmax agreed on all 6,705 benchmark decisions. ARENA got 6,026 optimal. III Direct repaired 223 of II's errors while spoiling 239. Guided repaired 84 and spoiled 86. [Solver counts](results/connect-exam.csv)
* **What transferred?** On the last 64 archived games per stream, agreement with a maximum-visit action rose from 2,463/5,005 (49.21%) for II to 2,720 (54.35%) for III. On first-seen boards up to reflection within each stream it rose from 2,035/4,129 to 2,217. On the unseen subset at plies 12–25 it rose from 856/1,872 to 933. Atomic averaging also got 2,720 overall and 940 in the middle. Dependent navigation got only 851 in the middle. This diagnoses imitation, with correlated positions and potentially repeated evidence between streams. It gives no competitive justification for additional predicates. [Per-history probes](results/transfer.csv) · [Ensembles](results/votes.csv)

## Decision

Keep the championship references frozen. The transferable element so far is the fitting procedure. The evidence does not establish a common competitive gain. New recurring navigation, ongoing intention, deeper recursive discovery and a fully recalibrated search policy were outside this bounded comparison.

Next test the value of a proposed override. On fresh autonomous games compare the incumbent and candidate moves after matched independent continuations, retain the option to abstain, and score collateral damage on a separate panel. Use unchanged eligibility and an equally large atomic control. In Othello repeat the Guided and Champion comparison against Edax and UCT 300 before increasing search budgets. In Connect Four require a positive prospective Direct comparison against II before funding a larger native clock tournament.
