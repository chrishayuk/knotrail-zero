# Foundation Championship 1 · native clock extension

Register before playing. Freeze all six incumbents at 13310480. Use the
Connect Four Guided and rollout UCT executables from that build and the
same native ARENA network, conversion and search as Stage 1. No learning,
model selection or opponent changes during this comparison.

Each of 100, 250, 500 and 1,000 ms per move gets 512 two-colour pairs
**per entrant**, 8,192 games total. Use the exact Foundation 1 six-ply
starts and seed formula. This enables a matched comparison, with no claim
that these are new independent starts. Rotate clock order across openings
and alternate which entrant plays first. Two bounded shards split opening
IDs by parity. Process CPU accounting carries credit or debt per seat
through the game. Count parsing, setup and disposal exactly as in the
previous clock comparison. Never substitute wall time. Every complete
pair must pass independent action replay before it enters the record.
Keep the full path, actual work and CPU per decision. No early stopping.

Primary endpoint is Guided score against native ARENA at one second.
The principal control is Guided minus UCT against that opponent on the
same starts. Treat other clocks as descriptive. Report W/D/L, means and
nominal 95% intervals from the sample standard deviation over paired
opening scores or their differences. A win is one point and a draw half.
Report no primary victory unless the lower limit exceeds 50%, or learned
advantage unless the paired lower limit exceeds zero. These are fixed
implementations on one machine. No general neural superiority inference.
The earlier Python result remains separate. No update to the video or site.
