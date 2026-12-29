# Neural Zero reference opponent

An independent, local AlphaZero-style baseline for Connect Four. Training takes no Knotrail data, pretrained weights, solver output or tactical labels. The player and trainer use Python, NumPy and PyTorch on one CPU thread. Knotrail Zero remains a separate, non-neural Rust player. The only integration at inference is a match request with a model name, move string and budget.

## Independent ARENA Education opponent

Run `scripts/fetch-arena.sh` and then `arena/build.sh`. The first command downloads [ARENA Education’s published Connect Four model](https://huggingface.co/arena-education/2.5-alphazero-connect4-weights) at a pinned revision to ignored local storage. The second embeds it in your local app. The third-party weights are excluded from Git. For the [solver comparison](../results/crossover/README.md), include `--exam` in the download command. `python3 neural/external.py` checks the file digests and reproduces the direct reference score.

**Match → Player → Neural opponents → ARENA AlphaZero** starts in direct mode. Change the budget for search with the local PUCT wrapper. The [adapter](external.py) loads only tensors with `weights_only=True` and uses top-first planes for empty, mover and opponent. The model is separate from the three local training runs. Use `neural/arena_server.py` for the extended four-model interface. The earlier `serve.py` stays available for reproducing the original three-player pilot.

## Play

[Zero Arena](../arena/README.md) bundles the three generation 8 parameter sets and the Python player. In Match open **Player → Neural opponents**, then pick XS, S or M. Choose Direct policy or a simulation count. The neural player returns its final tree when ready. A large model with a high budget can take many seconds per move. Local Rust games need no Python.

For neural games install NumPy and PyTorch in the interpreter you use. The run used Python 3.12, NumPy 2.4.2 and PyTorch 2.14.0. The app checks `ZERO_NEURAL_PYTHON`, /usr/local/bin/python3, /opt/homebrew/bin/python3 and /usr/bin/python3 in order. For a virtual environment launch the executable with an absolute path.

```sh
ZERO_NEURAL_PYTHON="$VIRTUAL_ENV/bin/python3" "target/Zero Arena.app/Contents/MacOS/ZeroArena"
```

The subprocess uses isolated mode, so packages must be installed in that interpreter, outside the user site. It accepts one JSON array per line. Columns are zero-based, with the bottom row filled first.

```sh
echo '["XS","550136",16]' | python3 -I -B neural/serve.py
python3 neural/test_player.py
```

## Train and evaluate

```sh
python3 neural/train.py XS work/my-xs --games 32 --sims 16 --generations 8
scripts/challenge.sh work/new-challenge
python3 scripts/challenge-audit.py
python3 scripts/challenge-chart.py
cargo build --locked --release --example challenge
python3 neural/replay.py
```

The first command trains a standalone model. The second runs the complete pilot in a **new** directory, with no changes to the app or shipped checkpoints. It writes per-generation checkpoints, an independent Knotrail training database and reports. The audit and chart commands check the archived results and regenerate the CSV and offline viewer. The last two commands build the Rust referee and replay all 576 direct head-to-head games from the shipped models, one board at a time. Actual CPU budgets, cutoff checkpoints and clock matches vary with the system. This experiment uses the last completed generation under 60 CPU seconds for each learner. A host which takes longer to complete even one generation cannot supply that comparison.

## Methods

- Two 6 × 7 input planes contain the current player's stones and the opponent's. A 3 × 3 convolution, batch normalisation and ReLU feed a stack of two-convolution residual blocks. The policy head maps two channels to seven logits. The value head uses one channel, a 64-unit hidden layer and tanh. All parameters start from PyTorch initialisation with seed 246001.
- The network supplies legal priors and a leaf value. Tree selection adds 1.5 times prior times the square root of parent visits divided by one plus child visits to the mean from the mover's perspective. Backup changes sign at each ply. A terminal leaf uses its outcome. The first simulation expands the root. With zero simulations a single forward pass selects the highest legal prior.
- Training adds 25% Dirichlet noise with concentration 1.4 to root priors. Play samples visit proportions for ten plies, then chooses by visits. A batch evaluates at most one leaf per active game per step. Each turn starts a new tree. Neural training targets are normalised visit counts and the final outcome from the current player's perspective.
- Each generation produces 32 games at 16 simulations per turn. Replay covers up to three generations. There are 32 AdamW updates of 64 sampled positions each, learning rate 0.002 and weight decay 0.0001. Half the training examples are reflected in expectation, including their target columns. The loss sums policy cross entropy and value mean squared error. Checkpoints are plain NumPy arrays loaded with pickling disabled.
- The Rust adapter in [challenge.rs](../examples/challenge.rs) runs the existing joint learner with the same generation size, search budget, seed, replay window, warm opening length and noise. It accepts every update. Knotrail reserves approximately one tenth of games for internal checks and fits its existing mix of outcome and search targets. Its initial player uses random playouts. Guided learned leaves evaluate legal replies. Search cost per simulation differs. These are different learning recipes under shared resource limits.
- Training timers count process CPU from after initialisation through each saved checkpoint. Peak resident set is for the whole training process including libraries and the database where applicable. Network inference batches independent games for fixed work. Clock play evaluates one position at a time. Inference costs exclude opponent communication. No GPU or external service is used.

See the [challenge report](../results/challenge/README.md) for measured outcomes and limits.
