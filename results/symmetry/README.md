# SYMMETRY · Where does reflection break?

**Sharing the five specialists’ scores across reflections raised direct playing score from 40.34% to 47.11% against MCTS-100.** Three additional opponent streams reproduced the advantage, 40.19% to 46.99%. Every one of the six histories improved on every stream. All historical policies, templates and weights stayed frozen. No inference search, solver answers or handcrafted tactics were added.

[Explore 233 first-move failures side by side](explorer.html) · [Protocol](protocol.md) · [Full results](summary.txt) · [Reproduction](reproduction.md) · [Parent study](../trust/README.md)

## Fresh examination · 008

A guarantee requires a win against every legal defence. Four new panels of 600 forced-win boards were paired across six histories. Counts are history–board cases, with 14,400 comparisons. A reflected position measures transfer of the same strategy opportunity and adds no extra independent sample.

| Direct player | Wins | Kept A+B | Gained | Lost | Still wins on reflection | MCTS-100 |
|---|---:|---:|---:|---:|---:|---:|
| A+B | 735 | 735 | 0 | 0 | 301 / 735 | 40.34% |
| Reversed tie order | 735 | 735 | 0 | 0 | 301 / 735 | 40.34% |
| Clear controller | 732 | 713 | 19 | 22 | 301 / 732 | 40.17% |
| Duplicate demonstrations | 735 | 685 | 50 | 50 | 288 / 735 | 40.17% |
| Reflected demonstrations | 701 | 679 | 22 | 56 | 285 / 701 | 40.06% |
| Canonical every decision | 554 | 420 | 134 | 315 | 554 / 554 | 39.70% |
| Canonical once, then keep it | 754 | 529 | 225 | 206 | 754 / 754 | 40.42% |
| Opposite frame throughout | 708 | 507 | 201 | 228 | 708 / 708 | 40.09% |
| **Shared specialist scores** | **1,124** | **556** | **568** | **179** | **986 / 1,124** | **47.11%** |

The predeclared primary test of keeping one canonical frame **failed**. It gained 19 net wins, paired 95% board interval −21 to +58, and lost 206 A+B guarantees. Perfect reflection consistency alone said little about strength. Choosing orientation afresh each move was particularly destructive.

The shared-score intervention was a secondary comparison. Its net change was **+389** (+52.9%), paired 95% interval **+330 to +451**. Panel changes were +80, +105, +107 and +97. Of the 568 additions, **321** were cases where A+B failed in both orientations. A fixed choice of orientation cannot account for those wins. Reflection retention rose from 41.0% to 87.7%. A+B retention was only **75.6%**. Keep A+B as the reference. No candidate met the lossless improvement requirement.

| History | A+B wins | Shared wins | Added / lost | Beyond either orientation | Playing score change |
|---|---:|---:|---:|---:|---:|
| 101 | 146 | 207 | 103 / 42 | 53 | +9.10 pp |
| 102 | 71 | 119 | 68 / 20 | 43 | +8.46 pp |
| 103 | 96 | 186 | 112 / 22 | 66 | +5.41 pp |
| 1 | 118 | 155 | 73 / 36 | 40 | +3.80 pp |
| 2 | 104 | 154 | 76 / 26 | 43 | +7.05 pp |
| 3 | 200 | 303 | 136 / 33 | 76 | +6.76 pp |

**Inventory and interpretation.** Relative to the entry player the shared arm kept 553 of 727 wins, gained 571 and lost 174. Of the additions, 516 were recoveries and 55 lay outside the recorded unreflected inventory. Of those 571 additions, 387 exceeded all the tested individual components. The inventory does not contain every historical policy in both orientations. The 55 therefore cannot be claimed as wholly novel strategies. A+B retained 727 of 727 entry wins here and 3,571 of 3,572 across five prospective examinations.

**Cost and replication.** The main matches covered 86,436 games per policy, every four-move opening in both colours across six histories and three opponent seeds. The [additional replication](replication.md) used another 86,436 per policy. All 36 history–stream comparisons favoured sharing. The same banks and openings were reused. On the first run decision CPU rose from 13.49 to 19.56 µs, about 45%. On the second it rose from 10.78 to 15.82 µs. Neither run measured equal-time strength. The score-sharing player adds no stored specialist weights.

## Where the asymmetry starts · 001–004

On the retired TRUST panels, the five specialists chose nonmirroring moves **35,342 times in 72,000 paired opening comparisons**. Every disagreement had a unique maximum in both orientations. Each specialist disagreed on roughly half of its examples. Reversing exact tie order rescued none. Pooling scores restored the mirror relation in all 72,000 comparisons.

Of 2,111 slots in the six latest dictionaries, 11 predicates were self-reflecting and 30 slots had a separate mirrored counterpart. None of those 30 paired slots had equal weights in the latest policy. The remaining **2,070 (98.1%)** lacked an exact mirrored list of offset and mask tests. Different predicates can implement the same behaviour. This is a syntactic count within banks.

| Paired observation at the root | Matches |
|---|---:|
| All five specialists propose mirrored moves | 4,245 / 14,400 |
| Same routing address | 6,351 / 14,400 |
| Same complete contextual feature vector | 2 / 14,400 |
| Same exception leaf given an active original leaf | 4 / 822 |
| Mirrored A+B move | 7,298 / 14,400 |
| Mirrored A+B move and same outgoing controller | 4,639 / 14,400 |

We traced one legal refutation for each of the **434** A+B wins lost to reflection. The move first diverged on decision one in 233 cases, decision two in 99 and later in 102. The two controllers had already differed in 93 cases. Supplying the original incoming controller at divergence restored the desired column in only two. Reversing tie order restored zero.

The mirrored column was available in 133 cases. In the other **301**, neither the five specialists nor any routed alternative offered it. A selector restricted to these proposals could not reproduce that particular action. Other winning choices may exist. Injecting the mirrored column and outgoing owner once restored the complete strategy in 67 cases, including 43 where the column had been unavailable. This intervention uses a historical answer and is diagnostic only.

## Why leaf 323 looked distribution-specific

| TRUST qualification source | Roots | Address 1055 | Leaf changed opening | Changed through two decisions | Opening gains | All gains |
|---|---:|---:|---:|---:|---:|---:|
| Weak search with exploration | 8,192 | 116 | 4 | 16 | 2 | 2 |
| Uniform legal play | 8,192 | 591 | 48 | 125 | 42 | 45 |

The opening exception was exposed **12 times as often** on uniform boards. Counting all legal replies to the same A+B opening still gives roughly eight times as many opportunities. The opening conversion counts are 2/4 and 42/48. Four weak-search exposures are insufficient to establish a reliable difference in quality. The single-leaf intervention lost zero guarantees in both qualification sources.

## What each intervention established

**005 · Reflected experience.** The two new routers learned from 393,235 unique board–controller sites within histories on successful protected training proofs. At 64,152 sites the frozen repertoire lacked the requested reflected column. Both fits omitted these sites. Duplicating the original demonstrations and adding reflected demonstrations each used 658,166 rows. The latter lost 34 guarantees relative to the duplicate control, paired 95% interval −57 to −12. This tests a constrained depth-four move router. It leaves specialist training untouched.

**006 · Canonical orientation.** Choosing the smaller relative bitboard pair each turn and keeping the initial orientation both made every tested guarantee mirror exactly. Reconsidering orientation every turn lost 181 net guarantees versus A+B. Carrying the initial frame gained 200 versus reconsidering it, paired interval +165 to +236. A single fixed frame can only express one of A+B's two existing strategies on each pair. Choosing the opposite frame confirms the accounting. Across these 14,400 cases, A+B won 1,161 in at least one orientation. Neither locked variant exceeded that union. No root was identical to its reflection. At a symmetric position a deterministic mirrored move can be impossible if the central column is unavailable.

**007 · Tied template scores.** For each candidate column, add each specialist's ordinary score to the score of the corresponding column on the reflected board, then take that specialist's best column. This reuses the same weights and dictionary in both orientations. No move is played during scoring. The existing selector, owner logic and optional gates stay orientation-dependent. Thus all five proposals can mirror while the final action differs. The final move mirrored on 13,013 of 14,400 fresh cases.

**Discovery control.** Starting with all 5,040 permutations of seven columns, replay paired random legal histories and eliminate permutations that change legality or terminal outcomes at any prefix. Identity and reflection were the only survivors after the first eight games and remained so through 256. The nonidentity map passed 4,096 held-out games. It matched the supplied reflection on every basis bit and action, so its execution uses the same fast path. We supplied the permutation family and correspondence between actions and columns. This shows identification within that family. The supplied and discovered transformations coincide and give no independent performance replication.

## Next test

The shared arm still loses 179 previous guarantees while producing 321 gains beyond both A+B orientations. Preserve those identities in the evaluation record and retire these panels. On fresh training experience compare sharing at the proposal stage with sharing at the selector and gate stages, first independently and then together. Keep A+B and the present shared scorer as frozen controls. Measure gains, losses, reflection transfer and decision cost jointly. A prospective replication on a new sealed population is needed before promoting the exploratory winner.
