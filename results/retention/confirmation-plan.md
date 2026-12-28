# Fixed confirmation protocol

The exploratory comparison selected Adam order 3 after seeing the five seed 3 fits on the original benchmarks. Freeze the 240-term policy with SHA-256 `10252b0866fc634ca7da5281209668491ee1d8a8b3aa14b78b2015c59f603214`. Apply the same order offset to seeds 1 and 2. Use no candidate substitutions. Compare against the early and final holders on every seed.

* Five new rollout streams 82001–82005, every four-ply sequence, both colours, 100 simulations against direct play. Report all streams. Also use 2,401 six-ply pairs from 93702.
* New solved games from 98201 and tactical games from 98202. Exclude training and prior evaluation roots and their reflections. Take 742 open solved positions and 300 per tactical level in deterministic order. Compare with the stronger of the corresponding early and late scores for each capability.
* Report inference CPU per move, term count and stored policy bytes. Record lost and gained answers individually. No use of the project's reserved final tactical set.
* The new population is an internal replication. The earlier benchmarks and the five exploratory fits are already visible. Independent training replication requires success on more than the selected training run.
