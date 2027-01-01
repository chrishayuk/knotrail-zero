# Players and evidence · local release candidate 1.0.0

The freeze uses research snapshot `45c6726`. Choosing a representative here preserves a reproducible learning stage. The earlier VALUE selection stays the competitive reference. No browser results were used to select or tune it. Search-free means a policy evaluates current legal actions without simulating continuations. The supplied 8×8 game adapter enforces flips, passes and scoring. Rust supplies feature operators, learning machinery and search. No neural component or exact evaluator is used by any of the eleven players.

## What runs

| ID | Computation | Search |
|---|---|---|
| random | Seeded uniform choice from the legal placements | None |
| early | IV history 671104 generation 1, first policy, 32 acquired local patterns | None |
| persistence | IV history 671104 generation 4, 72 base terms plus the repeated channel readout, arm 5 fit 0 | None |
| value | Zero Direct VALUE local mixed fit 1, selected on the earlier VALUE experiment | None |
| direct0 | Same decision architecture, fit 0, the matched parent used by both guided arms | None |
| consensus | One vote per fit (0, 1, 2), smallest index wins ties | None |
| graph | Zero V CONSUME depth-0 fit, base 671104 generation 4 plus 120 acquired adjustments on the learned table | None |
| uct | Conventional rollout UCT, no learned guidance | Adjustable |
| guided | Direct 0 sets a root prior with 55% on its proposal plus 45% distributed uniformly. Rollouts below | Adjustable |
| leaf | Conventional root with a leaf blend of 60% rollout and 40% signed occupancy estimate | Adjustable |
| champion | Guided root plus the same learned leaf blend | Adjustable |

**Naming trap.** The historical TWIN column “Value” means leaf. “Direct” means direct0. The earlier strongest VALUE fit in reference.csv is value. These IDs are fixed. “Champion” is a configuration name, with no claim to an established title.

The underlying Rust game, tree search, policy and channel executors were taken from the Othello research harness. The browser harness removes clocks, files, fitting and process orchestration. The VALUE deployment equations were ported from the research scoring pipeline to Rust. The graph player exports an executable projection, including the eight-row relation interpreter and scored terms. It carries neither the full learning repository nor a live graph editor. The inference code is inspectable in src/. build.py binds the model files into constants. The runtime remains usable with the original research checkout entirely absent.

### How the weights and relationships arose

- IV trained move patterns by self-play. The persistence programme first selected stable sites and same-owner links, then learned a second layer. The runtime reuses those clauses to convergence. Fit 0 uses stream 672001 and a channel head from stream 673101 (64 games at UCT 512). The score can use a source location even while empty. Only occupied predictions appear on the board.
- For history k = 0, 1 or 2, the Direct family reads the three generation-4 bases (671104+k) and their USE consumers (676101+k, 128 games with UCT 512). It compares contributions with no marks, one pass and closure. It applies the CONTINUITY stateless fit (677101+k), then judges the top two using VALUE's 24 local rules, gap and phase evidence. The mixed head uses JUDGEMENT experience (679101+k, 192 games at UCT 512, shuffle 680010+k). The selected adjustment is a threshold comparison. The six-empty specialist, tactical labels and teacher searches are absent at deployment.
- Graph fit 0 uses the 512-trajectory chain table from 674501. Prior marks helped discover it. Its interpreter starts empty and iterates to closure. The table also reproduces the earlier PERSIST mask for Direct. The graph consumer uses the 784006 and 802031 streams (128 games at 512, then 256 at 1,024). A term stores its ID, two observed signals, gate, parent and weight in millionths. Muting an output leaves later gates intact. Graph addresses belong to their own saved generation.
- The leaf estimator fits signed occupancy with ridge penalty 256 on 8,267 observations from 1,142 distinct ADDRESS games, starting at ply 26 then every five. Predictions are clipped to [−1,1]. It does not supply the VALUE comparison.
- Seeded uniform choices and early ties use stream 673201, search uses 677403. Each is keyed by seed and ply. Set ply to zero at the competition opening, including when the prefix is non-empty. To replay a recorded game directly keep all actions including pass. To regenerate its choices use the competition ply convention.

## Evidence guide

The eight exhibits are bounded replays or calculations from embedded records. Play, Arena and the term 1000 switch evaluate the engine live. Only 8×8 play is live. Do not attribute the inside examples to every player.

| Exhibit | Expected observation and limit |
|---|---|
| heatmap | The same 29,795 decisions from 512 uniform games across snapshots. Tied best actions split credit. Compare a square with its uniform share when legal. This is a conditional preference, not its strategic value. |
| persistence | Three histories selected all four corners. The first fresh panel recorded 1,466 site observations and 790 additional linked observations with no reversal. Blind repetition failed. In the recorded continuation G7 changes on turn 45. The positive trace is stream 672006 index 320 using programme 672003. |
| inference | Frozen 8×8 relationships on larger boards. The selected 32×32 case reaches 40 productive synchronous rounds. Independently replay all 12 examples with scale.py. Across 512 four-empty 32×32 boards the programme marked 401,620 of 494,961 permanent discs, with zero observed false marks. The longest trace was selected for depth. No claim about arbitrary positions or 32×32 playing strength. |
| node305 | Earlier persist-0-chain, history 0 after eight acceptances. Replace the sixth rule with rejected alternative 1 on the 1,024 four-empty boards of the second ACQUIRE challenge. Ten false disc predictions disappear, six true predictions are lost, zero output disagreements after restoration. The restoration has a different revision ID. See data/edit.json for all pins. The later review-0-chain zero-refutation stress examination used 17,408 boards and a different programme. |
| decision | In another graph, muting 1044 removes 0.111052 on the affected move. The same term saves a forced win on root 263 and loses one on 397. Every defence is included against the fixed player. Folding the adjustment into 1024 reproduces those two outcomes. |
| interaction | Five selected certificates from six fits. Each legal prefix admits eight continuations from three binary choices. All 1,056 original signals have zero alternating difference, so any linear reweighting also gives zero. In the example involving 1426, the acquired score margin has difference 28,488 millionths. This concerns reproducing that margin on those inputs. It does not prove that no other policy could select the same moves. |
| game6077 | USE history 1, White A7, forced Black B7. A8 then B8 finishes at −2 for White. Jointly remove base terms 22 and 23 to prefer B8, pass, A8 and finish at +14. |
| address | Four records across random and league. Intervene on one lookup while holding weights fixed. Recorded policy margins use the same continuation player after the changed choice. WDL uses perfect play. Direction varies. No net competitive advantage established. |

The short checks validate the records provided. Rebuilding the original graph from scratch requires the withheld research checkout. During preparation the native node 305 substitution and restoration were re-executed on a disposable graph copy. The original full strategy trees, address examples, 6077 contributions and difference witnesses were also checked. Replays never mutate research history.

## Reading the benchmarks

Both panels are **exploratory pilots**. Use wins plus half draws over games. A paired opening contributes its mean over both colours. Match low/high are nominal 95% intervals in percentage points using 1.96 sample standard errors of those means, clipped to [0,100]. With fewer than 24 pairs or constant observations the fallback half-width is 100 × sqrt(log(40)/(2n)). The standard start repeats seeds on one board. Intervals do not reflect architecture selection, seed-to-seed training variation or multiple comparisons. Avoid an aggregate Elo or a single combined leaderboard.

1. **benchmarks.json**, 74 historical rows, 7,200 games. TWIN core/deep/external use prefixes of 96 alternating 16-uniform and 6-uniform plus 18 UCT-30 openings, streams 689500+family and 689601+index within family. Standard uses eight pairs. Agent seeds 700000+2i+seat. Deep panels shrink with budget. The separate IV repeat row uses 512 sixteen-ply roots, opening stream 675202, keys 4000+i. CONSUME course uses 1,024 paired roots, first half of each 256-start block, opening seeds 880000+block, 880100+350×block+index for search and 883000+2×originalIndex+seat for matches. These two rows do not share TWIN's population.
2. **calibration.json**, 88 additional rows, 4,224 games. See PILOT.md. The 24 fresh pairs are common to every cell. This local review panel is withheld from the website. A player scoring 100% in 48 games still has substantial uncertainty.
3. **Exam**, same 1,024 six-empty positions, seed 689524, action seeds 698000+i. A correct action attains the best available win/draw/loss, including a forced loss. Each legal move was checked through all continuations using independent rules. Calibration reports Wilson 95% intervals. Historical delta columns compare with Direct 0. Guided corrected 106 and spoiled zero versus that specific parent. This is neither a whole-game rate nor a comparison with VALUE fit 1.

Numeric opponent codes mean UCT simulations per move. Fixed search entrants use 100 simulations. Random uses a uniform legal draw. ab uses depth-three alpha-beta and disc differential. Edax 4.6 uses one task, no book, levels 1 and 3. net uses the AlphaZero General public Othello checkpoint's legal policy argmax on signed inputs without search. Simulation counts are not clocks. External source and redistribution notes appear in RELEASE.md.

In evidence/paths.json.gz each historical tuple gives player, seed, seat (0 black), prefix length in turns, complete hexadecimal path, opponent, twice the entrant score, format and paired index. In panel.json each game stores player, pair index, seat, twice score and complete path, grouped by opponent. Each exam row stores prefix, alternating move/outcome pairs and moves in roster order. A byte of 40 hex is a pass. The evidence includes no external weights.
