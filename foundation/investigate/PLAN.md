# Learning to investigate • lock before generation

Parent 02f6ff40. No promotion. Othello, both seats, first OBSERVE source-1
offer with at least five legal opponent replies after **each** alternative.
Retain eligibility at 16–40 empties and stop permissions thereafter. Use
randomised four-reply pools per arm. Probe a reply by playing A (VALUE
index 1) for both sides to terminal after it. Same result if queried twice,
so require distinct replies. A paired probe costs two terminal lines, one
per action. Keep A on a tie in summed game points over the two probes.
Uniform allocation averages all 36 pairs of two-element subsets, not a
single lucky draw. Cache complete paths for offline counterfactual replay.
Charge auxiliary work separately. No solver.

Six disjoint histories. Seeds 7871100+h, 192 opening pairs each (8 or 16
plies), in order 64 for ordering, 64 for sequencing, 64 for imitation.
Disjoint opening exclusions through OBSERVE under symmetry. Only train
against A. Teaching target plays A on both sides with A restricted to
the remaining first replies in each arm, then resumes normal A.

* 001 uniform. 002 first random then maximise Hamming distance in active
  component maps of A at reply squares. 003 BENCH-060 pair separation on
  predicted subsequent moves from frozen variants (including A, raw and
  adjusted policy scorers). Rank only, no fictitious hidden truth.
  004 refute by trying A's highest-ranked opponent replies in succession.
  005 pooled Learn chooses a fixed pair of query criteria from the above
  four, trained on gain over expected uniform. On refusal use random order.
* 006 keep that first probe. Learn may replace the fixed second criterion
  using only first outcomes and pre-outcome observations on separate
  openings. Optimise incremental full game credit relative to fixed.
  Compare stopping, random second (exact expectation), each heuristic
  second and the same prefix's hindsight ceiling. One more control selects
  the second criterion with pooled Learn on the same evidence.
* 007 Learn on a third group imitates switch vs keep from 006 on static
  pre-probe attributes. Score zero-line inference independently.
* 008 freeze all six before generating new openings. Two different VALUE
  opponent policies (indices 0 and 2), absent as deployed opponents from
  training. They share components with A. Two disjoint 128-pair panels
  per opponent (7872100 through 7872103), both colours. Play the actual
  opponent from opening to end, and also score a fork forcing its first
  reply after either choice outside the four probes. New openings, no
  exposure of actual replies to the controller. Record occurrence of
  natural overlap. Unavailable offers count as unchanged in game metrics.

Primary test is learned sequence minus uniform on disjoint-reply game
credit across all games. Require positive on both opponents and nominal
95% paired t lower bounds above zero over 32 batches of 16 opening pairs
and six fits separately. Independent competitive check requires actual
sequence above A on natural games under the same criteria. No claim from
a single superior history. Use within-batch expected uniform switches at
each controller's actual rate as additional control. Measure interventions,
gross new and lost wins and neutral changes, sampled retention, per-policy
probe lines, plies and gate cost. All other comparisons exploratory.
Record all ties. Clustering by opening, tape reuse or transpositions do
not establish independent training histories of the underlying proposer.
No new championship or changes to shared code.
