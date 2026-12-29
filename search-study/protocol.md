# SEARCH 001–008

Freeze at Championship II 61b27813219a79b5ee5c8ba00a55099c3ac90f14. No new competitive release.
The primary comparison is 003 minus 002 against ARENA Guided at 100 ms per move.
Use 128 fresh six-ply opening pairs, both colours, paired mean score differences
with normal 95% intervals across openings. Also examine 25 ms and 004.
These are exploratory replications with lower power than the full championships.
Apply Championship II CPU accounting and its frozen opponent. Neither the clock
panel nor solver labels enter training. No selection by benchmark results.

001 uses original Guided. 002 uses Championship II Guided. For 003 through 007
retain the same final eligibility filter and root blend. In 003 blend at all
ordered nodes and in 004 through depth two inclusive. In 007 blend at interior
nodes only if every original policy probability is below 0.5. In 005 and 006
replace nonterminal child evaluation with a learned value using the original
evaluation, Direct scores and board occupancy. 005 uses root mixing only and
006 mixes everywhere. Fit a ten-coefficient linear regression with ridge 10
to final outcomes from the current side across 4096 Direct self-play games
with one in eight decisions uniformly random. Keep terminal values exact.

On the published 6705 decisive boards, compare Direct with Guided at prefixes
1, 10, 30, 100 and 1000. Score by sign. Use original Direct for 001 and III
Direct for the rest. The first simulation expands the root without visiting
a child, so III falls back to Direct. The original takes the best initial
evaluation. Require exact agreement with both frozen 100-simulation records.
