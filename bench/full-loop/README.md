# The learning loop at full size, as a regression benchmark

The owner asked on 27 December 2026 to keep this run as a permanent benchmark for Knotrail. It is private until this project is announced.

```sh
scripts/full-loop.sh work/full-loop                        # the released Knotrail
scripts/full-loop.sh work/full-loop-other PATH_OF_KNOTRAIL # another checkout
```

The script trains, exports the players and compares them with `SHA256SUMS`: the 30 players at the end of each generation, and the held-out positions of the last games.

| | |
|---|---|
| Setup | `learn --policy --game connect-four --seed 1 --generations 30 --games 2000 --sims 300` |
| Threads | 11. They change the time and nothing else |
| This project, first run | `cddbbd6`, state in Knotrail |
| This project, the reference | `987236a`, state in text files, 4 threads. Its 31 files have the same digests |
| Knotrail | v0.8.0, `da17de7f90a6431fc90a43d95a83e1405257ef31` |
| Compiler and machine | rustc 1.98.0, Apple silicon, macOS 27.0 |
| Last commit in the repository | `23b1067f53efaba3aa7e58e299bf61def40e6babdddfcf059b36d82f34e6f684` |
| The finished repository | 55,185,408 bytes, SHA-256 `e7dd7cc0e93e2910de37c3e6d1afabead257872feaa891163c829436b7f900be` |
| Time | 1,528 s, of which 8.9 s for storing, on a busy machine (`results/stored-loop-seed-1.txt`) |

- **The players must stay the same with any engine.** Commit identities need not: they are part of the engine's format, and v0.9 changes that.
- **The digests hold for this version of the learner.** A change to the learner, the search or the random numbers changes them. Then the old commit of this project is the one to run.
- **Other processors were not tried.** The players hold floating-point numbers, and `tanh` and `exp` can differ between systems.
- **The finished repository is not in git,** because of its size. It lies in `work/for-converter/full-run-v0.8.0.knotrail`, which git ignores, and is write-protected. It can no longer be made once v0.8.0 is gone. The owner decided on 27 December 2026 that the copy on this Mac is enough.
