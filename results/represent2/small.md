# REPRESENT-017 · Can the small-data gain be repeated?

In the original 32-games-per-history prefix, the refitted local controls scored 69.09% on development and the refitted spatial model scored 80.15%. Both used reflection averaging. This large gap motivated the following replication, excluded from championship selection.

Use eight additional blocks, starting at game indices 112, 224, …, 896, each containing 32 games per history drawn from the same three original histories. Remove a board and its reflection if seen in an earlier replication or the initial 32-game prefix. Within-block repetitions remain as before. All learners receive exactly the same oriented rows within each block. Rerun discovery from observations in that block. Log all accepted geometries. On each block refit two 256-table four-input learners (raw, spread) and one separate 32-channel neural control, using the previous per-board objective and 24 epochs. Use the same seed within each paired raw/spread trial. If discovery finds nothing, record the null intervention.

Report paired differences on development and, only after independent model freeze, on the fresh consequential panel. Use the eight disjoint training blocks to assess fit variability conditional on the common evaluation positions. These do not create eight new underlying teacher histories. Keep these tests separate from the primary comparison.
