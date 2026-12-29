# Scaling and representation checks

[Full comparison](README.md) · [Training qualifications](../../neural/test_qualification.py)

We used seeds 247001, 247002 and 247003 for each learner. Runs began from scratch with 32 empty-board self-play games per generation and 16 search simulations. We measured generations 8 and 32. Each direct matchup used the same first 96 opening pairs from the competition panel, 192 games per seed. The frozen 7,544-byte pilot comes from the earlier experiment and its training seed is separate.

| Learner | Games per run | Solver accuracy | Score vs pilot | vs MCTS 100 | vs same-seed Knotrail | vs own initial network |
|---|---:|---:|---:|---:|---:|---:|
| Knotrail | 256 | 56.37% | 38.80% | 14.58% | — | — |
| Knotrail | 1,024 | 57.01% | 47.22% | 21.61% | — | — |
| Neural XS | 256 | 48.39% | 8.94% | 8.68% | 17.97% | 66.32% |
| Neural XS | 1,024 | 49.43% | 25.95% | 11.46% | 36.98% | 72.22% |
| Neural S | 256 | 48.28% | 7.99% | 9.11% | 17.88% | 59.20% |
| Neural S | 1,024 | 49.09% | 22.48% | 10.94% | 36.81% | 70.66% |

All percentages are means over three fits. The XS scores against initialisation at 1,024 games were 44.27%, 90.10% and 82.29%. S scored 63.54%, 70.83% and 77.60%. The networks improved on average but training is variable and far from establishing convergence. The earlier 256-game graph pilot also outscored the average fresh graph fit on the public solver panel. Comparing only against it overstates the typical early advantage.

The three runs took 27–32 CPU seconds for Knotrail, 79–86 for XS and 309–316 for S at 1,024 games on this host. Training logs include cumulative CPU seconds per generation. All runs were concurrent with other work. XS and S are variants of the same independent trainer. We checked visit distributions, reward signs against a separate grid implementation, exploration, alternating value backup, three-generation replay sizes, finite gradients and parameter changes. These tests cannot rule out every training weakness.

[ARENA's configuration](https://huggingface.co/arena-education/2.5-alphazero-connect4-weights/blob/main/eval.json) uses 50 generations, 8,192 parallel slots, 42 plies per generation and 64 search simulations. [Completed games reset](https://github.com/ARENA-education/ARENA_materials/blob/9e20149f4/chapter2_rl/exercises/part5_mcts_alphazero/solutions.py) within the generation. That amounts to 17,203,200 scheduled decisions. We do not know the exact completed game count from these settings. One external checkpoint cannot establish its sample-efficiency curve. Neither local neural architecture crossed 50% against the frozen pilot in any of the 1,024-game runs. The separately trained ARENA model did. This does not identify a training crossover point.

## A controlled change to the last refit

For each seed we reopened a copy of the graph history and reconstructed the identical replay window from generations 29–31. The original refit reproduced the entire generation-32 checkpoint byte for byte. All three arms shared the same parent, experience, candidate and update limits. Costs of scoring different candidates can vary. No solver moves or ARENA targets were supplied.

- The usual value model limits template width and height to four. Policy offsets can already reach three cells either side of the candidate. In the wide arm we allowed value span seven and policy offsets up to six.
- In the early outcome arm we used the terminal outcome alone for value targets before 14 stones. The ordinary target averages search and outcome. Policy visit targets stayed the same.
- On the 512 early decisions at 100 simulations the ordinary arm got 922/1,536 across seeds. Wide got 925 and early outcome got 914. All direct scores were unchanged. The wide arm retained two longer-range value terms in one seed and no new long-range policy terms across all three.

This single-update test allowed wider patterns. It barely induced any. The hypothesis that richer whole-board relationships help remains open. The championship players were untouched.

[Refit counts](refits.txt) · [Decisions](range.txt) · [Rust experiment](../../examples/range.rs)
