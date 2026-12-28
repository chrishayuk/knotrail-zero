# EARLY-EXIT · Shortcuts that keep the controller

Written after calibration, profiling and timing, and before the held-out self-play, the matches or the strategy panels below were run. No sealed key is drawn by this study.

## What is compared

All methods use the frozen GENERALISE step-1,000 selector of the same six histories.

| Method | Decision |
|---|---|
| full | The selector as published |
| legacy | The published early exit, unchanged, with its published thresholds. This is the negative control |
| exit | The original specialist alone, compiled. Above a margin, play its move and compute the controller that the full rule would leave. Otherwise fall back |
| first | The 128-term policy. Above a margin, play its move and keep the previous controller, or take the original selector's choice on a first turn. Otherwise fall back |
| small | The 128-term policy alone |
| exact | The full selector with each template tested once for votes and scores. It has no threshold |

Exit and first fall back to exact. The controller matters to later moves only if a history has a carry bonus. A decision is **unsafe** if its move differs from the full selector's, or if the controller differs in a history with that bonus.

## Calibration

Each history plays 12,000 calibration games (key 1901001). Boards recorded by earlier studies are not sampled, nor are their mirror images. Each threshold is the widest whose one-sided 95% Wilson bound on unsafe decisions is at most 1%. The bound treats decisions as independent, which boards from one game are not.

## Rules, fixed before the evaluation

1. **Exact** qualifies if it makes the same moves, leaves the same controllers and reaches the same results as full in every measurement, and costs less CPU in all six histories.
2. A **shortcut** qualifies only if all of these hold.
   - On new self-play (key 1902001, excluding calibration boards) at most 1% of its shortcuts are unsafe in each history, and the upper end of the pooled 95% interval, resampling whole games, is at most 1%.
   - It costs less CPU than exact in all six histories. Otherwise it gives up fidelity for nothing.
   - It keeps at least 98% of the full selector's guaranteed wins, pooled over the panels.
3. No threshold or method changes after these results. A failure is reported as one.

The timing already seen shows that exit fails the cost rule in every history and that first fails it in some. They are still evaluated, to measure what a correct controller buys.

## Measurements

- **Matches:** every four-move opening, both colours, MCTS 100, key 1903001. Methods share the opponent's random numbers, so two games are equal until the first different move. Count games that diverge, games whose controller changes before any move does, and changed results.
- **Strategies:** guaranteed wins on the five earlier panels, each verdict reached by two traversals. All five have been read before, so they are exposed diagnostics. One historical root occurs in the seed 1 training probes. It is removed for all histories.
- **Timing:** the same decisions for each method on one thread, with methods in rotation for 25 rounds. Compare medians of the paired ratios.
