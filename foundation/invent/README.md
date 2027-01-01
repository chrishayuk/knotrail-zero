# Zero Foundation 2 · Can an acquired edit improve another programme?

**Keep Foundation 1.** Zero found a reproducible way to repair one acquired Connect Four conditional. The edited strategy recovered 39 guaranteed wins in a fresh examination. All 39 were immediate wins already available to Direct A. Across twelve new fits, exhaustive editing recovered none. The primary Othello-to-Connect Four transfer test failed.

[Offline board demonstration](Recovery.html) · [Executable notebook](Recovery.ipynb) · [Registered design](PLAN.md) · [Replication design](FOLLOWUP.md) · [Results](results/)

## What changed on board 8?

It is Amber's turn with six spaces left. The older programme chooses column seven. Direct A can win in column three. The learned guard asks whether the landing square proposed by A has more than six empty neighbours. When the guard is false the original fallback accepts B if its move lands above row four. The edit swaps the two branch inputs. Now the fallback chooses A after seven plies.

There are at most five other empty squares, so the guard is false. This stays true through every legal continuation. The fallback always chooses A, including when the two players agree. This proves equivalence in this region. The independently replayed action streams agree on all 256 replication roots. Earlier in the game the change still allows different play. Fifteen of 1,024 complete paths differed from Direct A.

In the original six fits, the extra 30 guarantees from exhaustive editing all came from **one** Connect Four fit. On a separate 256-position panel it moved from 173 to 212 guaranteed wins, with no losses. [The independent grid check](witness.py) confirms the winning move on every one of the 39 recoveries. This is a deliberately selected repair. In particular, the inherited first edit abstained here. Exhaustive search picked the same branch swap as the simple fixed control. Two edits tied at +5 nomination points and the earlier one won by the registered enumeration order.

## 001–005 · What Learn acquired

The raw material was five accepted scoring updates from Othello net fits 0 and 1. Each has a predicate, a proposed vote and an incoming vote. Zero also tried richer conditionals, retaining the guard and learning separate single-test votes on its two branches. It supplied the feature vector, conditional operator, two families, transfer targets and paired game objective. A history contains 64 disagreement roots for fitting, 64 for nomination and 64 for private screening. Each action is played to the end with both sides subsequently using Direct A. Wins score one, draws half. A positive nomination followed by a positive screen is required. Solver labels never enter this process.

The local [adapter](build.py) builds the hash-checked experimental Learn INVENT-009 code (2ce17172) against the Learn alpha engineering source (38e73612) and Core 0.10.2. It adds the conditional and [paired terminal credit](credit.rs) in place of exact answer matching. Learn supplies the three-reference catalogue, graph bindings, private redirection, mapping capture, composition and ranking. The alpha ledger reopens the acquired source library with discovery access only. Older provenance remains incomplete. Target scoring and acceptance are local experimental decisions. There is no live publication route. The frozen library and graphs are reconstructed from compact receipts.

* 17 of 60 Othello source trials passed. Five edits occurred. Three recurred at least twice and Learn composed the two remaining mappings. All five were already in the supplied catalogue. Composition here establishes executable reconstruction. It increases neither the catalogue size nor its expressive power.
* Reopened edited and protected callers matched the expected results on all eight triples. Updating the shared body everywhere would have changed 348 source screen votes and 224 Othello and 73 Connect Four target votes under exhaustive editing. Isolating the edit changed **zero** protected votes. Counts are uses across trials, with shared roots.
* The original target updates both have constant branch inputs. The inherited first choice on these targets reduces to always choosing A. On richer targets the first choice exchanges guard and true vote. It passed in zero of six Othello fits and one of six Connect Four fits. Across both target types three of 24 inherited proposals passed.
* The mapping and order-only routes returned exactly the same first-offer decisions. They share a ranking and a catalogue that can reproduce every mapping. This is a structural control. It cannot establish an independent advantage from executing acquired edits. Using the entire library in inherited order can alter tie-breaking.

## 006–007 · Equivalent implementations and reinvestment

[Specialisation](specialise.py) computes a conservative set of possible input triples from constants. On that set it enumerates decision trees minimising worst-case port reads, breaking ties by uniform total reads. Over the six wirings including identity on each of 24 targets, summed worst-case reads fell from 288 for a literal two-read conditional to 188. Constant propagation is a supplied optimisation. This post hoc compiler diagnostic says nothing about wall time or the cost of calculating a port.

The registered duplicate test evaluated six tables of eight bits per target, 1,152 outputs, and projected 672 entries onto possible triples. It removed 26 of 120 nomination scores while preserving all 24 exhaustive selections. Each score uses eight aggregated credit terms. The 208 avoided terms alone do not establish a net saving. We reuse no extra games. Putting the first two **distinct** offers into two nomination slots instead of the first two catalogue entries changed one original Connect Four fit. Its replacement was the all-A fallback. Mean score went from 48.63% to 48.86% there, with no changed guarantee. Both richer comparisons were unchanged. No accelerating discovery claim follows.

## 008 · Complete games against Direct A

Two sets of 128 paired openings per game, each played in both seats. Starts alternate eight and sixteen random placements. The same historical guards are used throughout. Othello A and B are VALUE fits 1 and 0. Connect Four A and B are Championship II Direct and Championship I Direct. Each row below averages six richer fits. Single use spends permission on the first disagreement, even if the rule keeps A. Repeated use re-evaluates every own disagreement. Fixed controls and random edits pass through the same screens. Random is the exact uniform expectation over all five first offers.

| Mechanism | Othello once | Othello repeated | Connect Four once | Connect Four repeated |
|---|---:|---:|---:|---:|
| A | 50.00 | 50.00 | 50.00 | 50.00 |
| B | 49.32 | 51.76 | 43.85 | 36.13 |
| Unedited richer conditional | 48.31 | 50.05 | 49.09 | 48.01 |
| Inherited first or order only | 48.31 | 50.05 | 48.96 | 47.82 |
| Fixed branch swap | 48.70 | 49.84 | 49.15 | 48.96 |
| Uniform first | 48.39 | 49.87 | 49.14 | 48.75 |
| All five in ordinary order | 48.70 | 49.84 | 49.27 | 49.17 |
| Extra fitted override | 48.76 | 50.13 | 49.35 | 48.54 |

Against the unchanged richer conditional, inherited repeated use changed Othello by exactly zero. Connect Four changed by −0.195 pp, with 95% intervals [−0.471, +0.080] over openings and [−0.697, +0.307] over fits. The two halves changed by −0.098 and −0.293 pp. Neither game passed. Neither richer inherited arm changed any endgame guarantee. The original Othello inherited arm exchanged three wins for three losses in one fit.

Growth examined 7,256 Othello and 4,008 Connect Four override candidates across both target types, sharing the same observations but spending much more search. The source and target trials share positions within history. The six refits condition on a single library and one historical target per game. The two interval types are separate paired t approximations. They do not estimate uncertainty across independently discovered families. Diagnostic arms were not adjusted for multiple comparisons.

## Independent Connect Four follow-up

[Receipts](results/repair.json) retain the frozen fit first and the twelve new fits separately. Every pair shares a start. All tests use repeated execution.

| Player | Selected fit on 512 new pairs | Twelve fresh fits on the same pairs |
|---|---:|---:|
| Unedited | 47.46% | 48.73% |
| Exhaustive edit | 50.10% | 48.78% |
| Revert to A on identical admissions | 50.00% | 48.81% |
| Ordinary growth | 48.63% | 49.60% |
| A alone | 50.00% | 50.00% |

The selected repair gained 2.64 pp [1.47, 3.81] over the damaged programme and 0.10 pp [−0.09, 0.29] over A. Only one of twelve fresh fits accepted an exhaustive edit. Across them, the gain was +0.049 pp [−0.005, +0.103] over openings and [−0.059, +0.156] over fits. The effect against same-admission reversion was −0.037 pp. Against A it was −1.225 pp [−1.722, −0.728] over openings. All eight recoverable fit-by-position losses relative to A remained. Ordinary growth recovered all eight. Neither result merits promotion.

**Next test.** Require an edit to show incremental value over a return to the parent at the very same opportunities. Record which parent already possesses each recovered win. Challenge the discovery mechanism with cases where neither parent succeeds. Keep all three populations separate from selection. A reusable Learn interface should preserve the protected callers, edit provenance, competing fallback and continuation scope independently.

## Reproduce locally

From the worktree root with assertions enabled, Python 3.12 and Rust are enough to check archived scores, legal games, terminal results and all-reply verdicts. No local engine archive is needed for this step. Open the notebook from its own directory. The HTML works offline.

```sh
(cd foundation/invent && shasum -a 256 -c SHA256SUMS)
bash foundation/invent/check.sh
```

For exact native regeneration use the [existing Foundation setup](../two/README.md), the four native programmes in [native.sha256](native.sha256), CPU Python dependencies, cached Cargo dependencies and the local Learn research snapshots. Set INVENT009 to the absolute LEARN-INVENT-009 root and LEARN_ALPHA to the alpha crate directory if the default sibling locations differ. Native hashes are specific to the build. Run only in an isolated checkout.

```sh
bash foundation/invent/check.sh --full
```

Existing source and transfer teaching batches are resumed and checked. In a clean disposable copy, give results an empty directory to regenerate those as well, then compare against the original checksums. The full check rebuilds the graph worker, reacquires from archived batches, verifies pins on cold reopen, regenerates the assessment games and trees and refits the twelve-history replication. It does not retrain historical players. Rust checks legality and outcomes separately from model identity.

[summary.json](results/summary.json) keys use o or c, 0 for original or 1 for richer, then once or repeat. The five fixed edits follow lexicographic order excluding identity. The play shards store full legal roots and either two terminal paths per policy or a depth-first action stream stopping at the first refutation. The index maps each arm to a policy slot. Duplicated and equivalent records are retained for replay. The complete audit covers 11,520 development continuations, 119,808 assessment games and 29,952 reply trees. These are records, not independent sampling units. The external Learn sources, Cargo cache and native build products are outside this local research commit.
