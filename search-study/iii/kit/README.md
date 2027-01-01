# Zero discovery · offline reproduction

Unzip, enter the directory and use a recent stable Rust compiler and Python
3.10 or later. No Cargo registry, weights, network, solver, GPU, website,
Knotrail checkout or external Python packages are required.

```sh
shasum -a 256 -c SHA256SUMS
python3 replay.py
```

**Try the learner first.** Compile discover.rs alone. Give it width and
height on the command line, then one pair of hexadecimal occupancy masks
per line on standard input. Bit x+8y represents column x and row y from
the bottom, starting at zero. The learner sees neither a terminal move
nor a winning length. It looks for same-colour sets of 2–6 cells shared
under shifts and reflection. A shape must be absent when complete. Every
one-cell deletion needs at least max(32, ceil(games/10)) observations,
counting both orientations. Output gives each surviving mask and its
minimum deletion support. The last line counts candidates and absences.

**Where the information enters.** The game engine knows when to stop.
The three .games files contain one last nonterminal prefix per random
game, zero-based columns. Stopping is informative. This reproduces fitting
from observations, not the original private split generator. The second
experiment uses the legal game, including its terminal rewards. The
.selection files mark the retained prefix lengths per game as bits,
reproducing reflection deduplication and exclusions without disclosing
unrelated evaluation data. They contain no action labels. experience.rs
recomputes every training preference over three plies. Unresolved leaves
score zero. The replay verifies hashes of these regenerated labels.

**What the learner chooses.** chain.rs consumes the mined masks, the
previously learned three-row eligibility filter (frozen input), and those
preference sets. It compares counts of incident shapes against counts
of distinct cells, testing both directions and thresholds 1 through 6.
It selects the widest observed coverage without a counterexample on
discriminating boards. The two counting operators were supplied. The
decision to use one and its parameters were fitted. The filter addresses
belong to this dictionary, so changing shapes requires retraining the
filter before interpreting stage two. Expected CSVs serve as checks only.

This reproduces the spatial and follow-on predicate fits in DISCOVER.
It does not retrain the earlier filter or score model, demonstrate that
the rule always transfers, or rerun the championship. The learner cannot
recover seven-cell shapes in its six-cell language. All three runs,
including the weaker incidence-only alternatives, are reported.
