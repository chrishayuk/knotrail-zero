# Reproduction and scope

The [competition](README.md) uses the original exported [championship players](../championship/README.md), the [pilot](../challenge/models/8.model) and ARENA Education’s [public weights](https://huggingface.co/arena-education/2.5-alphazero-connect4-weights). The [published network and board convention](https://github.com/ARENA-education/ARENA_materials/tree/9e20149f4/chapter2_rl/exercises/part5_mcts_alphazero) are implemented locally in [external.py](../../neural/external.py). The adapter executes no downloaded model code. The external player uses the same deployment path as the other neural players, including the local PUCT search when simulations are requested.

The [download script](../../scripts/fetch-arena.sh) pins both Hugging Face revisions and verifies the checkpoint and examination digests. On this host the 6,705 direct classifications reproduced the published count. This checks the policy path. It does not independently validate every network value or reproduce ARENA's own search stack.

## Review the recorded evidence

From the repository root, with the [Python dependencies](../../neural/README.md) installed, run the following.

```sh
scripts/fetch-arena.sh --exam
python3 neural/external.py
python3 scripts/crossover-audit.py
python3 scripts/opening-audit.py
python3 scripts/crossover-reserve.py
python3 scripts/clock-report.py
python3 scripts/crossover-view.py
```

The first audit uses a separate grid referee to check both colours, every move and the terminal result in the games. It checks individual decisions against the solver labels, agreement between replay and actual play, and consistency of exact values along the played path. The phase audit reports counts, repairs, regressions and paired changes. Open [the viewer](review.html) locally to replay the games without a server.

## Repeat the runs

To reproduce the exact match labels build [Pascal Pons' Connect Four solver](https://github.com/PascalPons/connect4) locally at the revision below. The opening book is used only by the post-game referee. These commands assume a fresh work directory and the C++ compiler provided with Xcode.

```sh
mkdir -p work/crossover
git clone https://github.com/PascalPons/connect4.git work/crossover/solver
git -C work/crossover/solver checkout --detach d6ba50d8aaf2308c769d9bf2abd42d90f34baf41
cd work/crossover
c++ -std=c++17 -O3 -DNDEBUG solver/main.cpp solver/Solver.cpp -o pons
curl -fLsS https://github.com/PascalPons/connect4/releases/download/book/7x6.book -o 7x6.book
echo 'f346cd449626fb81da93be0958e017ee854e5f74d85b6d38062357f5403aec53  7x6.book' | shasum -a 256 -c -
cd ../..
scripts/crossover.sh work/repeat-crossover
```

[The runner](../../scripts/crossover.sh) uses a **new directory** for experimental files. The developer commands inside the runner write relative paths, so do not launch individual producers over the recorded results. Training CPU, search counts and clock outcomes are machine- and load-dependent. Keep the same software versions and hardware for deterministic work comparisons. The recorded runs were executed in separate batches with other local work in progress.

## Reading raw rows

- Each match row lists two player names and their simulation fields, then first-player wins, draws, losses, one digit per game giving first-player half-points and every move string in order. Even-index games put the first named player first. Consecutive games share a starting position. The two uncorrected timed files use zero as a clock sentinel and record actual CPU in [cpu.txt](cpu.txt). These are separate from the six corrected budgets.
- The corrected files list milliseconds, game index, full move string, ARENA half-points, then one simulation-count/CPU-microsecond pair per move after the opening. The shards labelled extended increase the opening sample at longer clocks. Each uses disjoint game indices within a budget.
- The model examination files give name, simulations, optimal count and a string of column choices in the published dataset order. Recorded games and move choices use zero-based columns. The case 100 intervention uses one-based columns as in the earlier championship.
- In handoff rows A is ARENA Direct, G is Guided 100, and T is Guided 1,000. Each two-letter seat code specifies the first eight decisions and the remainder. The 128 starts are shared. Replays are controls, not independent new openings.
- A position label records loss, draw, win or a full column using L, D, W or X. The opening file's final field gives six moves in the order shown in its header.
- The 256 future confirmation starts are committed by [digest](reserve.sha256) and have no results. The generator requires distinct legal eight-ply boards and six-ply parents up to reflection. It excludes six-ply benchmark openings and six- and eight-ply public examination boards. It never evaluates those starts. This is a reproducible holdout, without a claim of cryptographic secrecy or absence from every historical self-play game.
