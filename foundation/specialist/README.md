# Specialist pilot

Registered before scoring. Local [Egaroucid for Console](https://www.egaroucid.nyanyan.dev/en/console/)
8.0.0 ARM build on macOS. [The default configuration](https://github.com/Nyanyan/Egaroucid/blob/364ca2c94ddcd465090bb4395119aa09ad4d7220/src/engine/setting.hpp)
enables NNUE. All weights remain external. No opening book. Each rating
here is a level setting, with no equivalence to an Edax level or tournament
configuration. No neural component was added to Zero.

| Player | Level 1 W/D/L | Score | Level 3 W/D/L | Score |
|---|---:|---:|---:|---:|
| Direct | 1/1/62 | 2.34% | 0/0/64 | 0% |
| Guided | 2/1/61 | 3.91% | 1/0/63 | 1.56% |
| Champion | 4/0/60 | 6.25% | 0/0/64 | 0% |

See [matched opening bootstrap results](summary.json) and [registration](PROTOCOL.md).
Just 32 shared opening pairs. A zero-width empirical interval for no wins
does not establish zero population probability. All 384 terminal games
were verified under independent Rust rules. All 8,082 native decisions
were re-queried. No match result used for training. The historical Pons
outcome exam gave Direct 2,683/3,111 unique-optimum and 3,290/3,594
multiple-optimum decisions. This is a diagnostic split of the original exam.

To repeat, use the [cup prerequisites](../cup/REPRODUCE.md). Check out the
upstream commit in tier1.json at work/egar/selected. Keep the six named
resource files from that release in bin/resources. Configure with
`cmake -S . -B build -DCMAKE_CXX_COMPILER=clang++ -DHAS_ARM_PROCESSOR=ON -DCMAKE_BUILD_TYPE=Release`
then `cmake --build build -j1`. Run `python3 foundation/specialist/match.py`
from Zero to create separate scratch records. Hash level 18 uses generated
hashes because upstream supplies no hash18 table. Cache cleared per game.
Exact replay by the opponent across processes is unestablished.
Use `python3 foundation/specialist/check.py` to check the archived records
and reproduce scores without installing Egaroucid. No additional
third-party models, code or binaries are distributed here.
