# How much investigation remains after local judgement?

This is a six-empty Othello decision study. The unit of resampling is a board, with the three frozen histories averaged within it. Scores are optimal win/draw/loss decisions. A different winning move still counts.

## Opportunity before further training

The 4,096-board replication yielded 12,288 paired decisions. The columns use the same boards and fits. A hindsight selector can save the other-only cases if it identifies them perfectly.

|Alternative to local|Both right|Local only|Other only|Neither|Hindsight gain in points|
|---|---:|---:|---:|---:|---:|
|Learned route|10,758|168|162|1,200|1.32|
|Single UCT 512 restricted to the pair|10,891|35|728|634|5.92|
|Single UCT 512 unrestricted|10,925|1|1,354|8|11.02|

The routing comparison has little upside. Even the union of the four observation families adds only 3.45 points. Perfect arbitration within the original proposal pair could add 6.30. The largest opportunity comes from letting investigations propose other legal moves. The rollout engine has no exact proof mode. This population is close enough to termination that rollout visits can approximate final consequences particularly well.

## Five prospective revisions

Each of three separate fitting histories gets 3,840 training and 2,560 validation distributions. The shared physical cache generated 30,720 practice distributions. The solver is called after all checkpoints are frozen. Acquisition uses centred log visit targets. A regularised linear head and 24 residual terms can promote conjunctions or exclusions of earlier activation flags. Each revision refits from cumulative evidence and competes with its parent for support on accumulated validation games.

|Wave|Optimal of 12,288|First successes|Recovered|Lost since prior|
|---|---:|---:|---:|---:|
|0|11,086| | | |
|1|11,234|325|0|177|
|2|11,239|41|55|91|
|3|11,294|83|77|105|
|4|11,314|50|59|89|
|5|11,316|21|65|84|

90.22% rose to 92.09%, +1.87 points (paired normal 95% interval +1.44 to +2.31). On the separate shifted panel 2,828 rose to 2,877 of 3,072. Every wave regressed on some board-fit pairs. First success is relative only to this sequence. The removed row compares the final model with compound terms disabled to the initial baseline. Its change counts are relative to that baseline.

On uniform boards atomic growth finished at 11,272, random allocation at 11,298 and pair restriction at 11,197. Removing the learned compound terms with the other coefficients frozen left 11,083. Refitting the simpler alternative closes much of this gap. There is little evidence here that the investigation schedule itself matters.

Under retrospective low-margin ordering the first grid point at 92% went from 15% of boards searched to 0%. The final interval includes values below 92%. This cost diagnostic assumes available margins across the panel. It measures investigation calls and omits added scoring cost. No online stopping rule or whole-game strength follows from it.

## Replay

From the repository root use the earlier VALUE and ADDRESS binaries and the INQUIRY rollout probe. Run the following in order under the existing study guard. Inputs and admissions are retained in results. To verify cached rollouts add the argument run to headroom.py and regen to streams.py and exam_cycle.py.

```
python3 search-study/intuition/headroom.py
python3 search-study/intuition/streams.py
python3 search-study/intuition/consolidate.py
python3 search-study/intuition/exam_cycle.py
python3 search-study/intuition/audit.py
```

The four reusable responsibilities here are proposal, investigation, judgement and consolidation. Measure each by removal, evidence cost, paired damage and repair, then subsequent investigation required. This is a local research note. Other projects and their specifications remain unchanged.
