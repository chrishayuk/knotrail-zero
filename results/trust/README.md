# TRUST · Which learned distinctions transfer?

**The only draft to pass both qualification waves tied A+B on the sealed examination.** Across six histories, TRUST-007 kept 769 of 769 A+B guarantees and acquired zero. Five histories reverted to A+B, and history 102 retained six learned exceptions. In that history all 77 existing guarantees survived and no new ones appeared. The primary improvement criterion failed. Keep A+B frozen.

[Explore by history and threshold](explorer.html) · [Protocol](protocol.md) · [All results](summary.txt) · [Reproduction](reproduction.md) · [Previous study](../interfere/README.md)

## What survives a change of population?

Each win requires the search-free player to defeat every legal defence. The sealed panels contain 2,400 new positions shared by all six histories, giving 14,400 history–board comparisons. The players use the same frozen banks. Each threshold prunes the existing protected trees. Qualification and examination use different games.

| Player | Leaves kept | Acquisition gains | Refreshed qualification +/− | Sealed +/− | Sealed net and paired 95% interval | MCTS-100 |
|---|---:|---:|---:|---:|---:|---:|
| A+B | 0 | 0 | 0/0 | 0/0 | 0 | 39.82% |
| Unfiltered | 1,929 | 2,433 | 120/515 | 42/80 | −38 [−60, −16] | 39.70% |
| TRUST-001 · 1 family | 1,611 | 2,432 | 118/451 | 37/70 | −33 [−54, −14] | 39.70% |
| TRUST-002 · 2 | 446 | 1,138 | 46/201 | 12/32 | −20 [−33, −7] | 39.89% |
| TRUST-003 · 5 | 36 | 193 | 7/34 | 1/3 | −2 [−6, +2] | 39.89% |
| TRUST-004–006 · 10, 25, 50 | 0 | 0 | 0/0 | 0/0 | 0 [0, 0] | Identical to A+B |
| Drafts before veto | 48 | 106 | 27/10 | 2/3 | −1 [−6, +3] | 39.78% |
| TRUST-007 · adaptive | 6 | 19 | 20/0 | 0/0 | 0 [0, 0] | 39.82% |

All candidates preserved the 15,625 acquisition wins. Gains and losses in the table are relative to A+B in each population. The adaptive row includes the effects of selection on the refreshed wave. Only the sealed columns test the final choice independently. The intervals resample boards within panels 4,000 times, keeping histories together. A zero-width interval means every sampled difference was zero. It cannot guarantee equality on future boards.

Increasing the threshold reduced both gains and damage. Fewer edits alone can explain much of this. To separate support from pruning, we also intervened on one leaf at a time inside the **same** full tree. The 36 leaves backed by at least five families were individually necessary for zero sealed gains. Reverting them one at a time rescued four loss events. The 1,165 leaves backed by just one family accounted for 27 necessary gain events and 33 rescued loss events. These interventions overlap, and the high-support group is small. The data do not establish that greater support improves transfer.

## How much independent support exists?

A distinction here is one path through one history's routing tree, including the action it selects. We reverted each candidate leaf to A+B everywhere it executed. It earned a supporting root only when removing it destroyed the complete new win. A strategy can depend on several leaves. A redundant leaf can be useful without being individually necessary.

| Minimum support | Counting roots | Counting games | Counting families |
|---:|---:|---:|---:|
| 1 | 1,611 | 1,611 | 1,611 |
| 2 | 647 | 447 | 446 |
| 5 | 105 | 36 | 36 |
| 10 | 11 | 0 | 0 |
| 25 | 0 | 0 | 0 |
| 50 | 0 | 0 | 0 |

The 1,929 original exceptions included 318 with no individually necessary acquisition win and 1,165 with only one supporting family. The maximum was nine families. Eleven apparently well-supported leaves disappeared at the ten-example threshold simply by counting games instead of positions. The further family grouping merged only one additional two-example case. This measures recurrence of a particular learned condition on won strategies. It does not count independent repetitions of an abstract strategic conflict. Related experiences may still occur in different families.

## What the refresh caught

The qualification games used two sources. One chose a random legal move on 25% of turns and otherwise used 100 conventional rollouts. The other sampled legal moves uniformly. Each wave contained one position from each of 8,192 separate games, paired across six histories. The verifier checked the actual player's complete responses without giving it a solver move. The second wave could veto an integrated revision once. There was no second attempt.

| History | Draft leaves | Acquisition +/− | First wave +/− | Refreshed wave +/− | Adaptive choice |
|---|---:|---:|---:|---:|---|
| 101 | 13 | 16/0 | 15/0 | 3/6 | A+B |
| 102 | 6 | 19/0 | 32/0 | 20/0 | Draft |
| 103 | 6 | 11/0 | 5/0 | 0/1 | A+B |
| 1 | 9 | 23/0 | 11/0 | 1/2 | A+B |
| 2 | 4 | 8/0 | 3/1 | 3/0 | A+B |
| 3 | 10 | 29/0 | 8/1 | 0/1 | A+B |

The 48 selected leaves gained 74 and lost two on the wave used for selection. On the refresh they gained 27 and lost ten. Three of the four initially clean drafts failed on refresh. Losses also appeared when combining leaves with no recorded individual harm in the original full tree. Testing the combined player matters.

## An exception supported by one training game

In history 102, leaf 323 at address 1055 had **one** necessary acquisition win. All five original specialists agree in that cell. The historical gate offers a different move, and the exception sometimes takes it. A minimum of two families would have eliminated this distinction.

After freezing the candidates we [tested every accepted exception](probe.txt) alone and removed each one in turn. We used only the qualification waves. In the six-leaf player, leaf 323 was necessary and sufficient for 27 of 32 additional wins on the first wave and **all 20** on the refresh. The other five together gained zero on the refresh. The single leaf lost no A+B wins on either wave.

But 45 of its 47 gains came from uniformly random play. Only two came from the equally large weak-search sample. This is a concentration of observed gains, with different numbers of winnable opportunities in each population. The single-leaf player was never entered into the sealed comparison. Its qualification performance is an exploratory finding.

## Reflection reveals a second limitation

Of the unfiltered player's 42 additional sealed wins, 18 remained wins when reflected. A+B also won 17 of those reflected positions. **Only one of 42 remained an advantage over A+B.** Across the 92 changed decision sites in these gained proofs, a reflected exception changed A+B at only one site. None fired the same original leaf and changed A+B on both sides. The move mirrored at 55 sites, but only 18 also preserved the next controller. A move can agree through fallback.

This asymmetry starts earlier. A+B won 769 original and 782 reflected cases, but just 335 in both orientations. The adaptive player also won all 769 original cases and 780 reflected cases in total. Tie breaking, specialist proposals and gate applicability can all change under reflection. This probe does not isolate their individual contributions. No surrounding pieces were modified. Reflected positions are paired diagnostics, never additional samples.

## Recovery, discovery and cost

A+B preserved all 766 entry guarantees and gained three. Across four prospective examinations it has retained **2,844 of 2,845** entry guarantees. The adaptive player had exactly the same guarantees on this examination. All three additions were recoveries among the 896 historical configurations per bank. There were zero discoveries and zero wins beyond the individual components among these additions. The unfiltered tree added 45 over entry, all recorded recoveries, seven of which also required composition relative to the tested individual components. It lost 80 entry wins.

Each playing score covers 86,436 games. The adaptive player scored 39.8214% versus 39.8150% for A+B after rounding to four decimals, a difference of 5½ game points, or about 0.006 percentage points. Direct CPU averaged 13.34 µs per decision for adaptive, 13.50 µs for A+B and 15.58 µs for the full tree under concurrent load. No speed or strength improvement is established. History 102's accepted rule file takes 350 bytes on top of the bank.

## What to test next

Separate **how often an exception helps** from **how widely it helps**. With the same six banks, compare proposals supported across different game generators with proposals supported equally often by just one generator. Match the number of leaves and the frequency with which they change A+B. Before using reflection as a veto, measure whether the frozen bank even offers the reflected move and whether the baseline itself preserves the mirrored strategy. Test the resulting player on newly drawn populations. All four TRUST panels are retired.
