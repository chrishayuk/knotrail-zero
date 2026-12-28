# INTERFERE · Can acquired behaviours coexist?

**On the training population, yes. On fresh boards the protected player got worse.** Separating decisions inside a routing cell let Zero recover 730 of 731 previously repairable failures in one direct player per history. All six histories accepted ten consecutive training improvements with no observed training loss. The same final revisions gained 39 guarantees over A+B and lost 76 on four new panels. The net change was **−37**, paired 95% board interval **−59 to −16**.

[Explore the conflicting decisions](explorer.html) · [Protocol](protocol.md) · [Full results](summary.txt) · [Reproduction and trace format](reproduction.md) · [Parent experiment](../behaviour/README.md)

## 001–002 · Conflicts at the same address

We replayed every proposal in the original order from its actual parent. Every root count, gain, loss, acceptance and final table matched. In the [explorer](explorer.html), try history 1, proposal 1. At address 990, changing column 5 to 1 helped one strategy. The same routing edit changed column 4 to 2 on another board and broke a different strategy. Both effects survived intervention on just the highlighted decision.

A strong conflict requires two witnesses in the same proposal, one gain and one loss. On a legal refutation of the losing policy we locate the first divergent decision. Starting from the winning policy, using the other action just at this board and incoming controller must break the guarantee from the root. For a strong conflict that must happen on **both** sides, at the same address. This tests reliance on a decision under a particular continuation. Other winning moves may exist.

| Diagnostic | Observation |
|---|---|
| Address collision | 1,527 of 1,529 damaging revisions had a gain and loss sharing an address. **1,526** had a strong conflict. |
| Missing context | Across 4,249 strong proposal–address combinations, the two witness sets never shared a board. Incoming controller alone fully separated 95 of those combinations. |
| Weight interference | All specialist and gate weights were frozen. Changing selection alone caused the damage. Independent weight refitting was outside this experiment. |
| Selection | The previous action remained available. Restoring that action at just the first divergence rescued the complete original win in 126,084 of 186,839 loss events. |
| Downstream effects | 152,739 losses first diverged after the opening. In 17,971 cases the revised choice still won with the old continuation. Other changes were necessary for those failures. |
| Mutually compensating repairs | No two individually damaging patches combined into a lossless gain from the fixed A+B baseline, including both overlay orders on differing writes. |

These mechanisms overlap. In particular a late failure can still depend on a single decision. A lone substitution broke 168,868 old wins, including 138,209 after the opening. No first divergence involved just a controller change. Every loss event counts one proposal and training root. The 186,839 loss events concern **5,233 distinct history–root pairs**. Traces contain the decisive evidence visited during proof or refutation. No enumeration of every possible losing line was needed.

## 003 and 006 · What joint publication can achieve

We held A+B fixed while considering the same patches again. Now 1,528 were individually damaging. The difference of one from the replay above is due to the parent. The search tested 190,465 unordered compatible pairs and 9,982 ordered conflicting overlays among those damaging patches. None saved every protected win while acquiring another.

For the exact search, a failing defence rules out any extension that leaves every decision on it unchanged. A patch is impossible in a consistent union if some failing line cannot be changed by any surviving compatible patch. Repeated elimination left 21 candidates across six histories. We enumerated all 123 distinct tables remaining across those histories, including their empty unions. Of these, 107 kept all A+B wins. The best total was **29 additional guarantees**, the same tables found by greedy qualification.

This is an exact ceiling for noncontradictory unions of the recorded writes. It excludes arbitrary new addresses, other action assignments or longer sequences of overwrites. In contrast, a diagnostic policy indexed by full board and controller could keep every A+B win and cover all **2,426** further training roots winnable by at least one recorded patch. This is a verified union of demonstrations. It is a lower bound on what richer policies could achieve. Keeping the first proven action where traces intersect is sound because successors have strictly more stones and every defence below that action has a winning continuation.

## 004–005 and 007 · Learning when a repair applies

Inside each routing address we trained a binary tree. It can consult the incoming controller, specialist agreements and activity of previously learned spatial templates at the proposed columns, including on the colour-reversed board. Every leaf either picks an existing action or defers to A+B. A mixed leaf at the depth limit defers. Only the diagnostic and training procedures use board identity. Direct execution uses no search, solved answers, historical teachers or table of board identities.

The protected version records the proofs of **all** wins of the last accepted player before adding the next batch. These include wins that arose without a corresponding demonstration. If a new example has identical observable features at that address, the earlier proof gets priority. Requalification checks complete strategies, including changes of control. This experimental consumer executes private candidate trees and saves their revisions locally. It makes no change to Knotrail's engine or the deployed default.

| Rule | Training gains over A+B | Original 731 restored | Fresh gains | Fresh losses | Fresh net |
|---|---:|---:|---:|---:|---:|
| Earlier compact archive | 29 | — | 1 | 3 | −2 |
| Controller and votes | 62 | 23 | 1 | 4 | −3 |
| Depth 4 | 1,090 | 326 | 18 | 31 | −13 |
| Depth 6 | 1,483 | 453 | 24 | 43 | −19 |
| Full basic tree | 2,423 | 729 | 40 | 70 | −30 |
| Minimum support of three | 1,116 | 305 | 18 | 29 | −11 |
| **Protected tree** | **2,433** | **730** | **39** | **76** | **−37** |

Each column uses the same six histories. All listed rules kept all 15,625 A+B training guarantees. Depth six was the first tested basic depth to win at least half of the 768 sampled failures overall, with 459. Depth four won 331. The protected tree won 752, including 22 of the 37 outside the original set of 731. The one miss within the original set was history 101, sample 9. The separate identity check rebuilt the action bank and compared it to the portable player.

The 731 count comes from patches generated for each particular sample. Applying all the distinct patches across all training roots extended coverage to 753 of the 768. The full union over 18,352 training cases contained 18,051 wins. The protected tree won 18,058, missing three from that union and adding ten outside it. This is a training comparison. The final protected files total 23,890 bytes across six banks, with 3,147 binary tests across 292 addresses. Maximum observed tree depth was 27. No global minimality claim follows from this sweep.

## 008–009 · Training success and independent failure

The basic learner accepted 18 of 60 proposals. Protecting prior proofs raised this to **60 of 60**. Of those 60 protected transitions on fresh boards, just two gained without loss, two were unchanged and 56 lost at least one guarantee. No history achieved two successive lossless gains. Each transition compares the same evaluation roots across accepted players.

| Player | Fresh wins | Kept from A+B | Score vs MCTS-100 | Thread CPU per move |
|---|---:|---:|---:|---:|
| Entry | 614 | 613 | 39.28% | 5.51 µs |
| A+B | 625 | 625 | 40.20% | 10.64 µs |
| Earlier archive | 623 | 622 | 40.18% | 10.60 µs |
| Controller and votes | 622 | 621 | 40.22% | 11.04 µs |
| Depth 4 | 612 | 594 | 40.07% | 12.47 µs |
| Full basic tree | 595 | 555 | 39.80% | 12.63 µs |
| Protected tree | 588 | 549 | 39.75% | 12.55 µs |

A+B gained 12 and lost one relative to entry, its first observed loss across three prospective draws. Across those draws it kept **2,078 of 2,079** and gained 31. It remains the frozen experimental reference.

Relative to entry, the protected player kept 540 of 614 wins, gained 48 and lost 74. All 48 were recoveries within the measured inventory, including 46 wins demonstrated by one of the 896 local configurations. Six also lay beyond the direct individual components. Composition can overlap recovery. There were zero discoveries relative to the measured inventory. The protected player retained 453 of 574 generation-100 wins, versus 480 for A+B.

The final protected player lost ground against A+B in five of six histories. Its 39 gains and 76 losses span 14,400 history–board cases on 2,400 fresh boards. All comparisons used identical boards and full legal defences. Bootstrap intervals keep histories together when resampling boards within each panel. They condition on the six trained banks. The independent game scores use 86,436 games per player and three matched opponent streams. CPU is descriptive under concurrent load. These panels have been retired.

**Implication.** The original address space imposed a measurable limit. More detailed exceptions overcame it on protected experience, while increasingly deep trees lost more fresh guarantees. A useful next test is to require evidence for an exception on separate, independently generated training populations before allowing it to modify A+B. Keep a third population sealed. Never train from these qualification failures.
