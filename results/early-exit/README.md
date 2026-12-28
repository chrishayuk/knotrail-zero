# EARLY-EXIT · Can Zero skip work and stay the same player?

[Protocol](protocol.md) · [Column definitions](columns.md) · [Previous study](../generalise/README.md)

**No shortcut qualified. A faster form of the full selector did.** Testing each template once instead of twice at disputed positions makes the same decisions for 31–35% less CPU in all six histories. Keeping the controller correct removed most of the published early exit's divergence, but the corrected exit still costs 27–57% more than the faster selector.

No sealed key was drawn. The faster selector returns the same move and controller as the published one, so it needs no new holdout.

| Method | CPU vs full, by history | Points vs MCTS 100 | Games that diverge | Guaranteed wins kept, of 838 | Verdict |
|---|---:|---:|---:|---:|---|
| Full selector, step 1,000 | 1.00 | 39.35% | – | 838 | reference |
| Published early exit | 1.21–1.39 | 39.59% | 1,668 | 830 | fails |
| Corrected early exit | 0.83–1.03 | 39.46% | 522 | 836 | fails on cost |
| Small policy first | 0.65–0.81 | 39.37% | 247 | 836 | fails on cost and one error rate |
| Small policy alone | 0.14–0.19 | 34.89% | 21,419 | 528 | fails |
| **One-pass full selector** | **0.65–0.69** | **39.35%** | **0** | **838** | **qualifies** |

Each method played 28,812 games. The corrected exit and the small policy first both fall back to the one-pass selector, so their savings against the published selector include its gain.

**Later correction.** The savings above are from the build of this study. After the next merge the same benchmark gave 22–30%, with the same verdicts. The one-pass selector is now [the default](../one-pass/README.md).

## The same move is not the same player

The published exit always hands control to the original specialist. The full selector keeps the previous controller if it proposes the same move. That controller earns a bonus on later turns in histories 102, 1 and 2, and has no effect on moves in 101, 103 and 3.

| Unsafe share of shortcuts, new self-play | 101 | 102 | 103 | 1 | 2 | 3 |
|---|---:|---:|---:|---:|---:|---:|
| Published exit | 0.71% | 28.18% | 0.65% | 19.97% | 19.24% | 1.05% |
| Corrected exit | 0.84% | 0.93% | 0.93% | 0.87% | 0.73% | 0.89% |
| Small policy first | 0.89% | 0.89% | 0.81% | 1.02% | 0.73% | 0.93% |

A shortcut is unsafe if its move is wrong, or if it leaves the wrong controller where that can matter. By moves alone the published exit was wrong on 0.95% of shortcuts, which hid the rest. In matches, 715 of history 102's 4,802 games left the full selector's path under the published exit, against 55 under the corrected one. The two have different thresholds, so this is not a pure test of the controller.

The damage in results was small. The published exit lost eight guaranteed wins and gained seven. The corrected exit lost two and gained five (95% interval of the net change −2 to +8). Its match points are within 0.25 of the others, too close to rank.

## Why the exit cannot pay

- **It skips cheap decisions.** On the timing positions, 97% of its exits came where all five specialists agree. The full selector stops early there anyway.
- **Its check is expensive.** Scoring one specialist costs about half as much as polling all five, because they share their templates.
- **It rarely fires.** At the 1% limit it covers 7–38% of decisions, by history.

The small policy is a much cheaper check. Put first it beats the one-pass selector in histories 103 and 3, by 1–3%, and loses in the other four. It covers 9–33% of decisions, 96% of them again unanimous. It would need wider coverage at the same error rate to be worth having. In history 1 its error rate of 1.02% also misses the limit.

Alone it keeps 528 of 838 guaranteed wins, though it also finds 209 others. A gap of 4.5 match points understates how different a player it is.

## What was measured

- **Calibration:** 12,000 games per history. Each threshold's 95% bound on unsafe decisions, and not only its rate, is within 1%. The published thresholds met 1% on the rows that chose them.
- **Held-out self-play:** another 12,000 games per history, without any calibration board or recorded root. The exit's pooled unsafe rate was 0.886% (0.835–0.931%, resampling whole games).
- **Strategies:** five panels that earlier studies had read, so these are exposed diagnostics. One historical root occurs in GENERALISE's seed 1 probes and is excluded, which leaves 2,999 roots. Two traversals agreed on every verdict. They share the selector's original tree and the learned weights.
- **Timing:** the same decisions for each method on one thread, in rotation for 25 rounds. The machine was running other work, so compare ratios within this study and not times with earlier ones.

The six histories are the same as before. Nothing here says how a newly trained history would behave.

## Reproduce

```sh
python3 scripts/early-exit-audit.py
cargo run --release --bin zero -- select --stage early-play --seed 101 --moves 4342 --method exact
```

Methods are full, legacy, exit, first, small and exact. Pass the printed owner as `--owner` on that side's next turn. The [script](../../scripts/early-exit.sh) repeats the study and needs the local work archives. The published implementation is unchanged in the code. The two Rust files extended here are [archived](previous/) for the CONTINUE manifest.
