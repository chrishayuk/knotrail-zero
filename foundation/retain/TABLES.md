# Frozen qualification receipts

## Connect Four

### Late

A optimal 511/512, B 418, missed by both 1. Overrides 0. Repairs by fit [1, 0, 0, 0, 0, 1].

* unused, n=511. Optimal proposal 49.87%, uniform 36.07%, paired pp 13.80 [11.78, 15.82]

Unique forced win recovered by all six generators on 0 roots. First examples [].

A optimal 510/512, B 423, missed by both 2. Overrides 0. Repairs by fit [0, 2, 2, 1, 2, 0].

* unused, n=511. Optimal proposal 50.52%, uniform 38.47%, paired pp 12.05 [10.13, 13.97]
* both miss, n=2. Optimal proposal 58.33%, uniform 58.33%, paired pp 0.00 (descriptive)
* missed win, n=2. Optimal proposal 58.33%, uniform 58.33%, paired pp 0.00 (descriptive)

Unique forced win recovered by all six generators on 0 roots. First examples [].

A optimal 1021/1024, B 841, missed by both 3. Overrides 0. Repairs by fit [1, 2, 2, 1, 2, 1].

* unused, n=1022. Optimal proposal 50.20%, uniform 37.27%, paired pp 12.92 [11.53, 14.32]
* both miss, n=3. Optimal proposal 50.00%, uniform 55.56%, paired pp -5.56 (descriptive)
* missed win, n=2. Optimal proposal 58.33%, uniform 58.33%, paired pp 0.00 (descriptive)

Unique forced win recovered by all six generators on 0 roots. First examples [].

### Middle

A optimal 442/512, B 412, missed by both 52. Overrides 0. Repairs by fit [20, 19, 21, 28, 19, 12].

* unused, n=512. Optimal proposal 59.44%, uniform 59.37%, paired pp 0.07 [-1.30, 1.45]
* both miss, n=52. Optimal proposal 38.14%, uniform 32.79%, paired pp 5.35 [-1.23, 11.94]
* missed win, n=45. Optimal proposal 40.37%, uniform 33.59%, paired pp 6.78 [-0.39, 13.95]

Unique forced win recovered by all six generators on 0 roots. First examples [].

A optimal 453/512, B 421, missed by both 43. Overrides 0. Repairs by fit [16, 7, 10, 17, 7, 10].

* unused, n=512. Optimal proposal 62.30%, uniform 61.46%, paired pp 0.85 [-0.45, 2.14]
* both miss, n=43. Optimal proposal 25.97%, uniform 28.14%, paired pp -2.17 [-7.76, 3.42]
* missed win, n=38. Optimal proposal 27.19%, uniform 28.77%, paired pp -1.58 [-7.76, 4.60]

Unique forced win recovered by all six generators on 0 roots. First examples [].

A optimal 895/1024, B 833, missed by both 95. Overrides 0. Repairs by fit [36, 26, 31, 45, 26, 22].

* unused, n=1024. Optimal proposal 60.87%, uniform 60.41%, paired pp 0.46 [-0.48, 1.41]
* both miss, n=95. Optimal proposal 32.63%, uniform 30.68%, paired pp 1.95 [-2.50, 6.39]
* missed win, n=83. Optimal proposal 34.34%, uniform 31.39%, paired pp 2.95 [-1.91, 7.82]

Unique forced win recovered by all six generators on 0 roots. First examples [].

## Othello conditional release

### First

A 159, B 163.

| Comparison | Gains | Losses | Net pp [95% CI] | Net by history | Wins outside A and B |
|---|---:|---:|---:|---|---:|
|hold vs A|11.00|9.50|0.29 [-0.93, 1.52]|[0, 3, 1, 0, 2, 3]|0.00|
|renew vs A|11.17|10.50|0.13 [-1.10, 1.36]|[0, 2, 2, 0, -1, 1]|0.50|
|learn vs A|14.17|13.17|0.20 [-1.33, 1.72]|[4, -2, 4, 2, -1, -1]|1.50|
|learn vs hold|7.17|7.67|-0.10 [-0.82, 0.62]|[4, -5, 3, 2, -3, -4]|1.50|
|learn vs renew|9.00|8.67|0.07 [-0.59, 0.72]|[4, -4, 2, 2, 0, -2]|1.50|
|learn vs visible|1.00|2.00|-0.20 [-0.42, 0.03]|[1, -1, -2, -1, -2, -1]|1.50|
|learn vs restart|3.33|4.50|-0.23 [-0.64, 0.18]|[3, 0, -3, -3, 2, -6]|1.50|

renew opportunities, switches, action changes across visited proof nodes [15789, 4265, 1269]

learn opportunities, switches, action changes across visited proof nodes [15718, 7533, 2203]

### Second

A 158, B 173.

| Comparison | Gains | Losses | Net pp [95% CI] | Net by history | Wins outside A and B |
|---|---:|---:|---:|---|---:|
|hold vs A|15.67|10.33|1.04 [-0.29, 2.37]|[0, 4, 12, 0, 6, 10]|0.00|
|renew vs A|17.67|12.50|1.01 [-0.42, 2.44]|[0, 10, 8, 0, 5, 8]|1.67|
|learn vs A|22.50|15.33|1.40 [-0.45, 3.25]|[12, 4, 4, 4, 8, 11]|2.17|
|learn vs hold|12.33|10.50|0.36 [-0.54, 1.26]|[12, 0, -8, 4, 2, 1]|2.17|
|learn vs renew|14.17|12.17|0.39 [-0.43, 1.21]|[12, -6, -4, 4, 3, 3]|2.17|
|learn vs visible|2.83|2.83|-0.00 [-0.39, 0.39]|[2, 0, -2, -4, -1, 5]|2.17|
|learn vs restart|6.00|5.83|0.03 [-0.49, 0.56]|[4, 2, -2, -2, -3, 2]|2.17|

renew opportunities, switches, action changes across visited proof nodes [16955, 5005, 1394]

learn opportunities, switches, action changes across visited proof nodes [17038, 7942, 2265]

### Combined

A 317, B 336.

| Comparison | Gains | Losses | Net pp [95% CI] | Net by history | Wins outside A and B |
|---|---:|---:|---:|---|---:|
|hold vs A|26.67|19.83|0.67 [-0.24, 1.57]|[0, 7, 13, 0, 8, 13]|0.00|
|renew vs A|28.83|23.00|0.57 [-0.37, 1.51]|[0, 12, 10, 0, 4, 9]|2.17|
|learn vs A|36.67|28.50|0.80 [-0.40, 2.00]|[16, 2, 8, 6, 7, 10]|3.67|
|learn vs hold|19.50|18.17|0.13 [-0.45, 0.71]|[16, -5, -5, 6, -1, -3]|3.67|
|learn vs renew|23.17|20.83|0.23 [-0.29, 0.75]|[16, -10, -2, 6, 3, 1]|3.67|
|learn vs visible|3.83|4.83|-0.10 [-0.32, 0.13]|[3, -1, -4, -5, -3, 4]|3.67|
|learn vs restart|9.33|10.33|-0.10 [-0.43, 0.23]|[7, 2, -5, -5, -1, -4]|3.67|

renew opportunities, switches, action changes across visited proof nodes [32744, 9270, 2663]

learn opportunities, switches, action changes across visited proof nodes [32756, 15475, 4468]

## Guided

| Player | Opponent | ms | W/D/L | Score % [95% CI] | Player ms | Opponent ms | Player sims | Lines | Probe CPU s |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|
|base|azg|5|24/3/37|39.84 [28.87, 50.81]|5.0002|12.5688|1250.8|0|0.0000|
|base|edax1|5|18/1/45|28.91 [17.45, 40.36]|5.0003|14.4526|1309.9|0|0.0000|
|base|uct|5|43/0/21|67.19 [56.77, 77.61]|5.0002|5.0002|1221.4|0|0.0000|
|renew|base|5|61/8/59|50.78 [42.69, 58.87]|5.0002|5.0002|1225.1|4327|0.5122|
|retain|azg|5|20/2/42|32.81 [21.72, 43.91]|5.0002|12.4656|1173.1|2354|0.2519|
|retain|base|2|59/9/60|49.61 [41.33, 57.88]|2.0002|2.0002|406.2|4389|0.4994|
|retain|base|5|62/6/60|50.78 [43.80, 57.77]|5.0002|5.0002|1205.2|4256|0.5062|
|retain|base|10|56/9/63|47.27 [39.24, 55.29]|10.0002|10.0002|2588.8|4396|0.5112|
|retain|base|25|54/9/65|45.70 [38.67, 52.74]|25.0003|25.0003|6790.0|4299|0.5079|
|retain|edax1|5|14/0/50|21.88 [11.15, 32.60]|5.0003|14.8859|1188.4|2252|0.2291|
|retain|uct|5|42/3/19|67.97 [56.92, 79.02]|5.0002|5.0002|1115.8|1832|0.2371|

* Retain minus renew vs base, 5 ms, paired pp 0.00 [-10.80, 10.80]
* Retain minus base vs uct, 5 ms, paired pp 0.78 [-14.38, 15.94]
* Retain minus base vs edax1, 5 ms, paired pp -7.03 [-20.46, 6.39]
* Retain minus base vs azg, 5 ms, paired pp -7.03 [-17.17, 3.11]

Replay decisions 257 with differing priors 56 where search followed selected vs other 49 1 . Subsequent policy changes 3

* Substituting base changes policy, prior, final action on [197, 40, 31] of 257 replays
* Substituting static changes policy, prior, final action on [60, 16, 12] of 257 replays
* Substituting renew changes policy, prior, final action on [36, 4, 3] of 257 replays

Timed roots 64

retain mean simulations, charged µs, probe µs [2521.89, 5032.02, 1388.95]

full mean simulations, charged µs, probe µs [1868.47, 5027.06, 2090.98]

Paired simulation change by opening 653.42 [401.58, 905.26]
