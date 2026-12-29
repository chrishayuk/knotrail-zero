# Can Knotrail Zero beat a neural self-play player?

**Yes, in this small training pilot.** The new Knotrail player won all three matchups with equal self-play experience, both directly and with 16 simulations per move. All three neural players were still weak against plain MCTS. This does not establish how a well-trained AlphaZero agent would perform.

[Explore the learning curves offline](curves.html) · [Download CSV](curves.csv) · [Training code and reproduction](../../neural/README.md) · [Play in Arena](../../arena/README.md)

## From scratch

Every player began without game experience. Each played eight generations of 32 games from the empty board, with 16 simulations per move. Each neural agent is our own independent AlphaZero-style implementation with two heads, residual convolutions, PUCT and terminal outcome targets. All three use the same hyperparameters. The Rust player used Knotrail's existing generation loop. No benchmark or solver answers were used in training. The earlier championship models were kept out of the matched comparison.

One training seed per configuration, 48 paired [openings](openings.txt) per comparison, 96 games. Scores below belong to **Knotrail**. Each draw is worth half. Parentheses show wins, draws and losses from Knotrail's side.

| Neural opponent | Direct vs direct | Both at 16 simulations | Both given 25 ms |
|---|---:|---:|---:|
| XS • 32 channels, 2 blocks | 97.92% (94/0/2) | 85.94% (81/3/12) | 90.10% (86/1/9) |
| S • 64 channels, 4 blocks | 95.83% (92/0/4) | 94.79% (90/2/4) | 95.83% (92/0/4) |
| M • 128 channels, 8 blocks | 92.71% (89/0/7) | 92.19% (88/1/7) | 98.96% (95/0/1) |

Each comparison uses the same ordered panel of six-ply starts, deduplicated by board and reflection, excluding the 384 championship positions and their mirrors. The external opponents run independently from Zero. The rules and move generator for neural play use a column bitboard. Each row measures one specific fitted opponent. Board pairs are shared across comparisons. They do not give independent training replications.

### How strong were these opponents?

At generation 8 the direct policies scored 96.88% (Knotrail), 82.29% (XS), 85.42% (S) and 79.17% (M) against uniform random moves. Against their own initial, randomly weighted policies, the trained neural players scored only 50.00%, 66.67% and 54.17% respectively. Size alone did not produce stronger players.

| Player after 256 games | Direct vs MCTS 100 | With 16 simulations vs 100 | vs 300 | vs 1,000 |
|---|---:|---:|---:|---:|
| Knotrail | 17.19% | 46.88% | 31.25% | 17.19% |
| Neural XS | 2.08% | 21.88% | 12.50% | 12.50% |
| Neural S | 4.17% | 15.63% | 10.94% | 6.25% |
| Neural M | 5.21% | 18.75% | 6.25% | 6.25% |

Direct used all 48 opening pairs. The search curves used the first 16 pairs, so each guided point represents only 32 games. A single win instead of a loss moves it by 3.125 points. Direct and guided rows answer separate questions.

No sustained crossing of MCTS 100, 300 or 1,000 was observed. Knotrail with search scored 51.56% against MCTS 100 after 64 self-play games and 64.06% at 512 games, but fell back to 40.63% at 960. The first four checkpoints are shared by all architectures. Only XS and Knotrail had the extra 512, 768 and 960 game checkpoints. Treat these as pilot curves. We cannot estimate reliable games-to-threshold figures yet.

## Cost and capability

| 256-game checkpoint | Training CPU | Peak process RSS | Model file | Consequential moves | Complete wins |
|---|---:|---:|---:|---:|---:|
| [Knotrail](models/8.model) | 3.37 s | 27.7 MiB | 7,544 B | 75/119 | 9/64 |
| [Neural XS](../../neural/XS.npz) | 13.22 s | 337.6 MiB | 179,810 B | 41/119 | 3/64 |
| [Neural S](../../neural/S.npz) | 65.54 s | 410.8 MiB | 1,228,274 B | 34/119 | 1/64 |
| [Neural M](../../neural/M.npz) | 328.04 s | 652.5 MiB | 9,530,642 B | 34/119 | 4/64 |

The Knotrail checkpoint contains 35 value terms and 80 policy terms. The networks have 41,274, 300,826 and 2,369,754 trainable parameters. The files hold model data, excluding the runtimes, optimiser, training archives and replay. Peak process memory includes the Python/PyTorch or Rust runtime. CPU measurements are implementation-specific and vary under concurrent load. Knotrail uses an optimised native implementation. The neural pilot uses Python tree traversal and single-threaded PyTorch CPU evaluation.

The [independently solved panel](../tournament/endgames.txt) is an existing diagnostic set. We counted optimal direct moves where a move can change the result, then tested each of the 64 winning roots against **every legal defensive reply** until a counterexample or a full win. The masks in the examination files track individual strategy identities in panel order. A direct policy's guarantees are not the same as first-move accuracy or search-assisted strength.

From generation 6 to 8, Knotrail retained 8 of 10 guaranteed wins, lost 2 and acquired 1. XS retained 0 of 2 and gained 3. S retained 1 of 7 and gained none. M retained 0 of 1 and gained 4. These small counts measure the same roots across updates. No player preserved every previous guarantee over this interval.

## Compute and clocks

The separate 60 CPU-second comparison uses the last whole generation under the same cap. Knotrail completed 66 generations (2,112 games in 57.83 s). XS completed 30 (960 in 59.61 s), S seven (224 in 54.07 s) and M one (32 in 23.71 s). M's second checkpoint took 61.45 cumulative seconds. This is a common ceiling with substantial unused allowance for M. A continuously interruptible trainer might produce different results.

| Opponent | Knotrail score, direct | Knotrail score, 16 simulations |
|---|---:|---:|
| XS | 85.94% | 87.50% |
| S | 82.29% | 91.15% |
| M | 92.71% | 93.75% |

Fixed simulation counts do not equalise the work per simulation. Knotrail evaluates candidate replies at leaves. The neural agent evaluates one network at a leaf and batches across independent games. Timed matches use one board at a time and measure process CPU, excluding interprocess communication. Each search finishes at least two simulations. On the initial 5 ms clock the M network averaged 7.09 ms against 5.03 ms. The 25 ms follow-up reduces this distortion. Over the 25 ms matches Knotrail averaged 25.14 ms per move, compared with 25.32 ms for XS, 25.52 ms for S and 26.31 ms for M.

## Historical references

A separate exhibition gave the original [Zero Direct and Guided](../championship/README.md) the same opponent panel. The references have substantially more training history. Guided used 16 simulations here to match its opponent. These exhibition games do not enter the from-scratch comparisons.

| Opponent | Zero Direct vs direct | Zero Guided vs 16 simulations |
|---|---:|---:|
| XS | 94.79% | 92.19% |
| S | 95.31% | 91.67% |
| M | 95.83% | 97.92% |

## Evidence

The [audit](../../scripts/challenge-audit.py) covers 11,424 games across all comparisons. For each player K, XS, S or M, the training log gives cumulative CPU seconds and peak RSS in bytes on this Mac. The run files preserve the entire direct ladder and neural matches. The search and ladder files give additional learning curves, the control files cover random and initial opponents, and the clock files cover the longer allowance. In match files scores are from player A's perspective. Each digit is A's half-points (0, 1 or 2) for one game. Consecutive digits are the two colours on one board. Player IDs encode name, generation, simulations and CPU allowance in microseconds. In timed rows the clock controls the number of simulations. Opening strings are zero-based, while endgame move strings are one-based.

All 576 direct matches against the three neural players also reproduced game by game with [single-board inference and the Rust referee](../../neural/replay.py).

Run `python3 scripts/challenge-audit.py` to check raw scores, opening isolation, solved moves and turnover. Use `scripts/challenge.sh` for new training runs. This experiment makes no claim about DeepMind's systems, GPU-optimised implementations, competitive mastery or asymptotic learning efficiency.
