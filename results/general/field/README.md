# A championship without search

Four players, nobody searches, and everybody plays everybody on 1,024 openings with both colours. The [rules](PROTOCOL.md) and the openings were committed first, and it was played once.

**The new Zero won it, and beat all three others.**

| Player | Mean over three pairings |
|---|---:|
| **The new Zero** | **66.72%** |
| ARENA Education's network | 60.24% |
| Zero III Direct | 46.97% |
| Zero Direct, of Championship I | 26.07% |

| Pairing, 2,048 games each | Score of the first [95% range] |
|---|---:|
| The new Zero v the network | 54.57% [52.93, 56.20] |
| The new Zero v Zero III Direct | 66.28% [64.75, 67.82] |
| The new Zero v Zero Direct | 79.32% [77.83, 80.81] |
| Zero III Direct v the network | 39.77% [38.09, 41.45] |
| Zero III Direct v Zero Direct | 67.43% [65.91, 68.95] |
| Zero Direct v the network | 24.95% [23.41, 26.50] |

The new Zero is the player of [the official match](../official/README.md), from the same file, and the result against the network agrees with the one there. It says nothing about play with search.

```sh
cargo build --release --example zero
python3 results/general/field/check.py target/release/examples/zero
```
