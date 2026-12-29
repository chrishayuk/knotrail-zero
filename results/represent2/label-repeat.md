# REPRESENT-030 · Repeat the recommendation comparison

The single-label correction and full-set expansion each improved head-to-head play by about five points in the initial run. Repeat the three conditions from REPRESENT-029 with independent optimiser seeds 307140 and 307141. Same data order on disk, same learned prefix, same 256 four-input mixed lookups. Repeat all three fits in each seed and use the initial greedy readout with the prefix. Do not try to improve or choose the incumbent. Keep all six fits in the isolated teacher experiment.

Average per opening over just these two new seeds, then report the paired score differences for correction and set expansion. Recheck guarantee turnover and fresh accuracy. The new seeds measure sensitivity to fitting order on fixed data. The original examination is already open and provides no additional independent test of generalisation. These are not independent training histories.
