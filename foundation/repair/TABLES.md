# Repair qualification tables

Intervals are normal approximations over independent boards or colour pairs, conditional on frozen fits. Repeated fits share assessment boards. One half point for a draw. No correction for multiple exploratory tests.

## Panel 0

A guarantees 172 wins and B guarantees 172. B alone wins 26. The first consequential divergence occurs at own turns 1 to 4 with counts [11, 12, 3, 0]. The witness gate adds 21 with zero losses.

| Selector | Mean gains | Mean losses | Net pp vs A [95% CI] | Net counts by history |
|---|---:|---:|---|---|
| strict | 0.00 | 0.00 | 0.00 [0.00, 0.00] | [0, 0, 0, 0, 0, 0] |
| neutral | 17.50 | 17.17 | 0.07 [-1.78, 1.91] | [3, -4, 0, 0, 0, 3] |
| commit | 10.50 | 11.17 | -0.13 [-1.35, 1.09] | [0, -2, 2, 0, -3, -1] |
| renew | 9.67 | 11.17 | -0.29 [-1.46, 0.87] | [0, -1, -2, 0, -2, -4] |
| two | 10.83 | 11.33 | -0.10 [-1.31, 1.11] | [0, -5, 3, 0, 0, -1] |
| release | 10.50 | 11.17 | -0.13 [-1.35, 1.09] | [0, -2, 2, 0, -3, -1] |
| reverse | 7.67 | 8.17 | -0.10 [-1.05, 0.86] | [0, -1, 0, 0, -1, -1] |
| repairs | 12.83 | 11.33 | 0.29 [-1.07, 1.66] | [0, -2, 7, 3, 1, 0] |
| commit vs renew | 6.00 | 5.17 | 0.16 [-0.38, 0.70] | [0, -1, 4, 0, -1, 3] |

The final row compares the same fitted selector under two execution rules. Expectations below are exact uniform draws at the same intervention count for each history.

| Selector | Event | Opportunities | Selected | Found | Random | Surplus pp [95% CI] |
|---|---|---:|---:|---:|---:|---|
| alarm | unwinnable | 235 | 435.33 | 214.67 | 199.81 | 2.90 [2.25, 3.56] |
| alarm | fixable | 105 | 435.33 | 86.00 | 89.28 | -0.64 [-1.23, -0.05] |
| alarm | A fails | 340 | 435.33 | 300.67 | 289.09 | 2.26 [1.56, 2.96] |
| alarm | B repairs | 26 | 435.33 | 21.00 | 22.11 | -0.22 [-0.56, 0.13] |
| alarm | B harms | 26 | 435.33 | 22.17 | 22.11 | 0.01 [-0.26, 0.28] |
| relative | unwinnable | 235 | 217.17 | 101.00 | 99.68 | 0.26 [-0.42, 0.94] |
| relative | fixable | 105 | 217.17 | 44.00 | 44.54 | -0.10 [-0.62, 0.41] |
| relative | A fails | 340 | 217.17 | 145.00 | 144.21 | 0.15 [-0.50, 0.81] |
| relative | B repairs | 26 | 217.17 | 10.50 | 11.03 | -0.10 [-0.37, 0.17] |
| relative | B harms | 26 | 217.17 | 11.17 | 11.03 | 0.03 [-0.27, 0.32] |
| repair | unwinnable | 235 | 249.33 | 118.17 | 114.44 | 0.73 [-0.05, 1.50] |
| repair | fixable | 105 | 249.33 | 50.17 | 51.13 | -0.19 [-0.81, 0.43] |
| repair | A fails | 340 | 249.33 | 168.33 | 165.57 | 0.54 [-0.20, 1.28] |
| repair | B repairs | 26 | 249.33 | 12.83 | 12.66 | 0.03 [-0.25, 0.32] |
| repair | B harms | 26 | 249.33 | 11.33 | 12.66 | -0.26 [-0.61, 0.09] |

## Panel 1

A guarantees 179 wins and B guarantees 188. B alone wins 31. The first consequential divergence occurs at own turns 1 to 4 with counts [21, 9, 1, 0]. The witness gate adds 26 with zero losses.

| Selector | Mean gains | Mean losses | Net pp vs A [95% CI] | Net counts by history |
|---|---:|---:|---|---|
| strict | 0.00 | 0.00 | 0.00 [0.00, 0.00] | [0, 0, 0, 0, 0, 0] |
| neutral | 22.00 | 15.83 | 1.20 [-0.74, 3.15] | [9, 7, 9, 0, 4, 8] |
| commit | 12.67 | 9.33 | 0.65 [-0.60, 1.90] | [0, 5, 4, 0, 7, 4] |
| renew | 15.00 | 12.17 | 0.55 [-0.82, 1.92] | [0, -4, 6, 0, 8, 7] |
| two | 13.67 | 11.50 | 0.42 [-0.92, 1.76] | [0, -4, 6, 0, 7, 4] |
| release | 12.67 | 9.33 | 0.65 [-0.60, 1.90] | [0, 5, 4, 0, 7, 4] |
| reverse | 10.50 | 9.83 | 0.13 [-1.04, 1.30] | [0, -2, 3, 0, -1, 4] |
| repairs | 16.50 | 10.83 | 1.11 [-0.38, 2.59] | [0, 13, 9, 4, -1, 9] |
| commit vs renew | 6.67 | 6.17 | 0.10 [-0.54, 0.73] | [0, 9, -2, 0, -1, -3] |

The final row compares the same fitted selector under two execution rules. Expectations below are exact uniform draws at the same intervention count for each history.

| Selector | Event | Opportunities | Selected | Found | Random | Surplus pp [95% CI] |
|---|---|---:|---:|---:|---:|---|
| alarm | unwinnable | 205 | 437.00 | 188.00 | 174.97 | 2.54 [1.93, 3.16] |
| alarm | fixable | 128 | 437.00 | 104.83 | 109.25 | -0.86 [-1.48, -0.25] |
| alarm | A fails | 333 | 437.00 | 292.83 | 284.22 | 1.68 [0.97, 2.40] |
| alarm | B repairs | 31 | 437.00 | 25.83 | 26.46 | -0.12 [-0.45, 0.21] |
| alarm | B harms | 22 | 437.00 | 17.00 | 18.78 | -0.35 [-0.78, 0.09] |
| relative | unwinnable | 205 | 222.33 | 87.83 | 89.02 | -0.23 [-0.94, 0.48] |
| relative | fixable | 128 | 222.33 | 55.17 | 55.58 | -0.08 [-0.72, 0.56] |
| relative | A fails | 333 | 222.33 | 143.00 | 144.60 | -0.31 [-0.99, 0.36] |
| relative | B repairs | 31 | 222.33 | 12.67 | 13.46 | -0.16 [-0.53, 0.22] |
| relative | B harms | 22 | 222.33 | 9.33 | 9.55 | -0.04 [-0.33, 0.25] |
| repair | unwinnable | 205 | 255.17 | 103.00 | 102.17 | 0.16 [-0.60, 0.92] |
| repair | fixable | 128 | 255.17 | 63.17 | 63.79 | -0.12 [-0.82, 0.57] |
| repair | A fails | 333 | 255.17 | 166.17 | 165.96 | 0.04 [-0.68, 0.76] |
| repair | B repairs | 31 | 255.17 | 16.50 | 15.45 | 0.21 [-0.10, 0.51] |
| repair | B harms | 22 | 255.17 | 10.83 | 10.96 | -0.03 [-0.24, 0.19] |

## Search-free whole games against A

| Method | First 64 pairs | Second 64 pairs | Overall % [95% CI] | Scores by fit |
|---|---:|---:|---|---|
| commit | 49.15 | 49.87 | 49.51 [48.54, 50.49] | [50, 49.41, 49.41, 50, 49.41, 48.83] |
| neutral | 47.20 | 49.35 | 48.27 [45.01, 51.54] | [46.88, 48.44, 45.9, 50, 51.95, 46.48] |
| release | 49.15 | 49.87 | 49.51 [48.54, 50.49] | [50, 49.41, 49.41, 50, 49.41, 48.83] |
| renew | 48.96 | 49.87 | 49.41 [48.58, 50.25] | [50, 48.83, 49.02, 50, 48.83, 49.8] |
| repairs | 48.63 | 49.15 | 48.89 [47.74, 50.05] | [50, 49.41, 48.44, 49.02, 48.24, 48.24] |
| reverse | 49.09 | 50.07 | 49.58 [48.74, 50.42] | [50, 49.61, 49.8, 50, 49.22, 48.83] |
| strict | 50.00 | 50.00 | 50.00 [50.00, 50.00] | [50, 50, 50, 50, 50, 50] |
| two | 48.70 | 49.80 | 49.25 [48.27, 50.24] | [50, 48.63, 49.61, 50, 48.24, 49.02] |

## Guided pilot against Foundation 1 Guided

| Player | First 64 pairs | Second 64 pairs | Overall % [95% CI] | CPU ms per move, trial / rival | Mean sims, trial / rival | Probe calls | Probe lines | Probe CPU s |
|---|---:|---:|---|---|---|---:|---:|---:|
| commit | 48.83 | 47.66 | 48.24 [42.78, 53.71] | 2.0002 / 2.0002 | 519.8 / 551.1 | 256 | 1961 | 0.425 |
| literal | 42.58 | 33.59 | 38.09 [33.35, 42.82] | 1.7490 / 2.0002 | 275.9 / 585.8 | 256 | 2011 | 0.410 |
| renew | 50.00 | 50.39 | 50.20 [45.20, 55.19] | 2.0005 / 2.0002 | 480.3 / 575.5 | 1023 | 8372 | 0.873 |
| static | 44.14 | 50.00 | 47.07 [41.70, 52.44] | 2.0002 / 2.0002 | 564.7 / 574.8 | 0 | 0 | 0.000 |

Commit minus renew, paired pp -1.95 [-8.86, 4.96].

Commit minus static, paired pp 1.17 [-6.24, 8.58].

Commit minus literal, paired pp 10.16 [3.00, 17.31].
