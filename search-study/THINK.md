# THINK · When should Zero keep searching?

Championship II stays frozen at 61b2781. This maintenance study uses
[existing SEARCH records](README.md) plus one deterministic replay. No new
games, training, tuning, matches or reserved openings were needed.

## THINK-001 · Two reversals on one board

After columns **2, 1, 4** (one-based), only column 4 preserves a win with
perfect play. Independent assessment row 201, zero-based, is encoded as
`103`. Both candidates remain eligible throughout the search. The final
selection compares visits first, then mean reward when visits are tied.

| Simulations | Visits to 3 | Visits to 4 | Choice | Perfect outcome |
|---:|---:|---:|---:|---|
| 100 | 12 | 54 | 4 | Win |
| 281 | 105 | 106 | 4 | Win |
| 282 | 106 | 106 | 3 | Loss |
| 1,000 | 603 | 225 | 3 | Loss |
| 8,337 | 3,334 | 3,334 | 3 | Loss |
| 8,338 | 3,334 | 3,335 | 4 | Win |
| 10,000 | 3,334 | 4,997 | 4 | Win |

At 282 the mean estimates are −0.1728 and −0.2840 for columns 3 and 4.
Column 3 wins the tie. At 8,338 the estimates still favour column 3
(−0.2175 versus −0.2296). The extra visit puts column 4 ahead. This
explains the final choice at each switch. It leaves open why the search
assigned those rewards. A tie-breaking change alone would not fix the
large visit gap at 1,000.

[The replay](data/overthinking.json) stores the one-based opening, every
change of choice and one column digit per root visit. Simulation one expands
the root. The first digit therefore belongs to simulation two. The exporter
compares visits, rewards and decisions with the frozen native player at 14
checkpoints. The website additionally checks the frozen WebAssembly player at
11 checkpoints. Solver evidence supplies the independent verdict only.

## THINK-002 to 004 and 006 · Retrospective diagnostic

Use only the choices at 10, 30 and 100 simulations to split boards.
If any of the three choices differ, call the board unstable. Ask what
would have happened if only those searches had continued to 1,000.
Each record contains multiple prefixes of a single search.

| Earlier choices | Boards | Move changes after 100 | Corrections | Regressions | Net |
|---|---:|---:|---:|---:|---:|
| Same | 5,973 | 398 | 134 | 50 | +84 |
| Changed | 732 | 241 | 75 | 32 | +43 |

Instability signals an opportunity for a change in either direction. It
misses 134 of the 209 corrections. Even the opening above looks stable
at these checkpoints. Falling back to Direct on every unstable board at
100 would repair 71 errors and spoil 178 good decisions, a net loss of 107.

Continuing only the 732 unstable searches gives **6,172/6,705 (92.05%)**
against 6,129 at 100 and 6,256 at 1,000. That uses 198.26 simulations per
board on average, excluding any cost of monitoring or storing the tree.
The expected gain from picking 732 boards uniformly is 13.86 correct
decisions. Matching the number picked in each phase gives 12.62 in expectation.

| Stones already played | Continued | Actual net | Expected net, uniform in phase |
|---|---:|---:|---:|
| 0–11 | 286 | −4 | +1.71 |
| 12–25 | 319 | +29 | +8.20 |
| 26–41 | 127 | +18 | +2.70 |

This is a post hoc comparison on related, previously examined boards.
The uniform control is an analytic expectation. There is no matched-clock
claim, independent confirmation or trained stopping policy here. Do not use
these solver outcomes as learning targets. [Counts](data/think.csv) ·
[Allocation](data/allocation.csv)

## Reproduction and next work

Run from the repository root with the SEARCH dependencies installed.

```sh
cargo test --offline --release -j 1 --manifest-path search-study/Cargo.toml overthinking -- --ignored
python3 search-study/think.py
shasum -a 256 -c search-study/SHA256SUMS
```

For a future low-priority run, test whether the visit margin and reward
disagreement predict a correction or a regression better than the choice
history alone. Train only from autonomous outcomes. Retain a random
allocation control and uniform search at the same total cost. Defer branch
allocation (005), reuse between turns (007) and matched-clock qualification
(008) until there is independent evidence of transfer. Keep the production
player, QLM and the confirmation reserve separate.
