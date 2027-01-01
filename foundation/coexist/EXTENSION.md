# Follow-up registered after both primary panels

The simple control and two fits switch only on a strict increase in
sampled outcome score. A guaranteed win gives A the maximum possible
score. The third fit can switch on disc margins even at that maximum.
Test a supplied veto on switches whenever all eight incumbent probes
won. This requires no solver. It can miss genuine gains. This is an
analytical safeguard motivated by the first results, not a learned rule.

Freeze the original three fits. Replicate on 2,048 fresh six-empty starts
(seed 919202) disjoint from the earlier sets. Compare each original and
vetoed selector with the fixed strict comparison. No new teaching.
For a separate cumulative test start with A, append B, then every other
accepted Othello export in original run and proposal order (omit policy
duplicates of A and B), then both underlying VALUE fits, incumbent first
on ties. Keep the winning branch fixed throughout the continuation.
Score each policy independently on identical board-seeded random tapes,
cache scores and never resample the incumbent. Report the verified winning
set after every addition and the union ceiling. Compare 1, 2, 4, 8, 16 and
32 paired probes per policy, eight primary. This is cumulative routing of
already learned paths, without new training. It costs more as the library
grows. A larger probe count need not dominate a smaller one.

Use independent Rust verification of every policy proof and identity-level
assertions after every addition. Report observed gains, losses, proposals
selected and the extra simulated games. No post hoc promotion.
