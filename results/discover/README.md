# Zero III · When two alignments need different replies

[Try all seven defences](inspect.html) · [Design](protocol.md) · [Frozen programs](models.json) · [Qualification plan](assessment.md) · [Evidence](evidence.sha256)

**Three training streams independently selected the same additional computation.** Given a candidate move, it counts distinct playable cells across the alignments that move would help complete. Counting the alignments themselves missed an important distinction. Sometimes one defensive move blocks several of them.

The new player demonstrated **61 verified improvements on the 206 held-out positions where it changed a move**. This is a targeted analysis of changed decisions. On 512 independent games the new program scored 38.77% against ARENA Direct, up from 38.18% with the previous filter. Only three opening pairs improved. This campaign supports a claim about acquiring a reusable computation. A broad competitive advantage remains unestablished.

## What Zero was given

The environment knows the rules, including when to stop a game. The miner gets the board dimensions and the two occupancy planes immediately before the final move of each training game. It never sees that move, the winning length, a list of lines, terminal labels or the reward. **Stopping is informative.** The absence of a shape from unfinished games can be a consequence of the rule that would have ended the game. There are other explanations for absence, including the distribution of positions.

The hypothesis class is supplied. It contains unordered same-colour sets of two through six cells, shared by translation and horizontal reflection. The algorithm counts how frequently each one-cell deletion is present when the whole set never occurs. The cutoff, max(32, number of games / 10), was chosen in [REPRESENT](../represent2/discovery.md) and left unchanged here. The [environment and referee](../../scripts/discover.py) know which sets win. The [Rust miner](../../examples/discover.rs) receives anonymous bit masks on standard input and imports no game code. This also clarifies the distinction between termination and learning in the [earlier report](../represent2/README.md), which remains sealed.

### 001–002 · How much transfers?

All entries count **exact recovery of the full placement set** across three independent random streams per game. We restarted the learner at each checkpoint on nested samples. The game variants share seed numbers. The number of candidate relationships depends on board size.

| Board | Goal | Gravity | Winning placements | 32 games | 128 | 512 | 2,048 |
|---|---:|---|---:|---:|---:|---:|---:|
| 3 × 3 | 3 | No | 8 | 0 | 3 | 3 | 3 |
| 4 × 4 | 3 | Yes | 24 | 0 | 3 | 3 | 3 |
| 5 × 5 | 4 | No | 28 | 0 | 3 | 3 | 3 |
| 7 × 6 | 4 | Yes | 69 | 0 | 3 | 3 | 3 |
| 8 × 5 | 4 | Yes | 61 | 0 | 3 | 3 | 3 |
| 6 × 5 | 5 | Yes | 20 | 0 | 0 | 3 | 3 |
| 7 × 6 | 5 | Yes | 44 | 0 | 1 | 3 | 3 |
| 7 × 4 | 7 | Yes | 4 | 0 | 0 | 0 | 0 |

On the same 7 × 6 board with different outcomes, the miner selected different lengths. The original 7 × 6 implementation independently returned identical selected masks and support counts at 2,048 games for standard Connect Four. By 512 games all 21 in-class runs had the correct geometry. This bounds the sample size on these streams. More checkpoints are needed to find when recovery becomes reliable.

At 2,048 games the recovered geometries made **zero mistakes over 522,351 legal placements**, including 15,352 winning placements on 512 additional games per in-class environment. We count the shared examination once per environment. These observations are dependent. In the negative control the learner selected nothing and missed all 10 winning placements in 76,692 opportunities. An audit correction excluded partial opening attempts rejected by the identity filter. This did not change the training streams or the inferred masks. [All checkpoints](geometry.csv) · [Placement counts](placements.csv)

### 003–006 · A learned computation becomes an input

We used the [earlier autonomous student](../represent2/renewal.md), its compact mixed scores and its independently induced three-predicate filter as the unchanged starting point. Its previous training used Zero's own Guided visits and short game outcomes. The new miner recovered the same geometry from each of three new standard-game streams. Field identities were checked before using the earlier program. Only standard Connect Four received this second-stage experiment.

For each legal choice, group incident sets by their size, counts of our pieces, opposing pieces and currently playable cells. The first family can count the sets in a group. The second can also form a union of their other playable cells and count distinct members. The learner tests both threshold polarities from one to six. No fork, trap, double-threat, specific piece count, target threshold or policy action is supplied. The **union operator and the grouping language are supplied**. The induced composition is specific to the observed consequences.

From each history take the distinct boards and their mirror identities from ply six onwards. Train only on three-ply minimax outcomes computed from the rules, treating unfinished leaves as neutral. A test restricts the earlier eligible moves when it selects a proper, nonempty subset. Among boards where eligibility still leaves both preferred and inferior choices, require the restriction to keep only preferred choices whenever it changes that set. Select the test covering the most such boards with zero observed exceptions. Preserve prior score order within the surviving moves. The scorer and earlier predicates never change. Direct execution examines the board once per component and performs no simulations.

| Stream | Unique boards | Remaining discriminating boards | Best incidence count | Best including shared cells |
|---|---:|---:|---:|---:|
| 308001 | 30,112 | 874 | 2 | 447 |
| 308002 | 30,147 | 805 | 4 | 422 |
| 308003 | 29,814 | 843 | 6 | 459 |

Each fit chose `1-4-2-0-2-0-2`. Read the fields as distinct cells, size four, two of ours, none of theirs, two legal cells, greater than or equal to, threshold two. This is a human interpretation after fitting. The incidence-only fits all differed. The larger grammar considered more candidate predicates. This is a test of the available operator, not an equal-capacity comparison. [Fitted rules](fitted.csv) · [Learner](../../examples/discover_chain.rs) · [Episode counts](episodes.csv)

**Example.** In zero-based sequence `13402631126055463`, the previous player chose column 4. Following `433022` defeats it. The new player selects 3. Its two opportunities terminate at 2 and 4. Every legal defence allows an immediate win at one of those cells. Conversely, after candidate 2 on `21531466406041501506`, two alignments depend on the same cell in column 3. A single reply covers both. The [interactive replay](inspect.html) uses human column numbers 1–7. The [transcript](witness.txt) uses 0–6.

### 007 · Preservation and turnover

The fourth stream, 308005, supplied 27,784 positions disjoint from all three new fitting streams up to reflection. Of these, 338 also occurred in the older scorer or filter evidence. Of the 206 changed decisions, two were such transpositions. Three-ply preferred-choice accuracy rose from 15,578 to 15,706 of 15,888 consequential boards. There were 128 gains and no losses, including 72 gains at plies 12–25. On the earlier solver panels the rule improved 15 of 5,473 consequential decisions and 24 of 6,705 public decisions with zero observed losses. Those panels are reused, and the earlier fresh panel gained only one decision at plies 12–25. [All panels](panels.csv)

| Complete strategies | Bare scorer | Earlier filter | Incidence extension | Distinct-cell extension |
|---|---:|---:|---:|---:|
| Earlier 855 nontrivial winning roots | 713 | 726 | 723 | **726** |
| New 908 late roots, all outcomes allowed | 196 | 202 | 200 | **203** |

The new panel includes every held-out position from ply 26 with no immediate finish. It is a count of guarantees, with no assumption that all roots can be won. The previous filter and then the distinct-cell extension preserved every guarantee on both panels. The incidence extension lost five and two respectively, gaining two and zero. The extra win is absent from the scorer and prior filter on this panel. Its novelty relative to Zero's entire history is unknown. [Identities](guarantees.csv) · [Prior roots](old-proofs.txt) · [New roots](new-proofs.txt)

**Why the extension can preserve wins.** Assume the [earlier certified program](../represent2/proof.md), the verified spatial geometry and an unchanged deterministic fallback. If the earlier program offers immediate wins, every eligible action wins. With a single mandatory block, there is nothing to narrow. Multiple unanswerable threats or no safe actions preclude a guaranteed victory. Otherwise the earlier filter excludes actions exposing an immediate winning reply. Any newly selected action creates two distinct legal finishes. They occupy different columns. The defender can take only one and cannot win immediately. The earlier first predicate then takes a finish. On an unchanged choice apply induction to all replies. This argument covers the particular learned program and assumptions. It gives no general safety guarantee for an arbitrary learned threshold or a refitted scorer.

#### What changed on the 206 affected boards?

A post-hoc breadth-first check against every defence, limited to 2,048 player calls per root, proved 195 wins for the extension. On 105 the earlier player also had a guarantee. It could be defeated on 30 more. The remaining 60 earlier results exceeded the check budget. On another 11 every legal choice lost immediately to some reply, as checked separately. The input test alone is insufficient where no safe action exists.

A second, exploratory check used the new player as a defender and then varied its replies across eight deterministic random schedules on the 60 unresolved boards. **31 further legal defeats** were replayed. That gives **61 confirmed recoveries**, including 35 at plies 12–25 and 60 absent from the older scorer and filter samples. The earlier player remains unresolved on 29 boards. A single legal defeat disproves a guarantee. No number of sampled victories proves one. The new player's wins were checked against all defences. These are selected cases within the holdout and overlap the late panel. Do not add the counts or infer a population acquisition rate. [Bounded comparison](counterfactual.csv) · [Follow-up](refutations.csv)

### 008 · Autonomous Direct championship

The first stream was nominated before fitting. All programs were locked at 551030b before matches. Each entrant played both colours on 256 newly sampled eight-ply starts, with no inference search. These starts are separate from the 256 reserved confirmation openings. The earlier six-ply results use a different distribution.

| Player | Wins | Draws | Losses | Score vs ARENA Direct |
|---|---:|---:|---:|---:|
| Compact scorer | 171 | 41 | 300 | 37.40% |
| Earlier filter | 175 | 41 | 296 | 38.18% |
| Incidence extension | 174 | 42 | 296 | 38.09% |
| Distinct-cell extension | 178 | 41 | 293 | **38.77%** |

The primary comparison was +0.59 percentage points (paired normal 95% interval −0.07 to +1.25). Three pairs gained half a point each as a fraction of the pair score. The other 253 pair scores were unchanged. A two-sided sign test on only the three nonzero differences gives 0.25. Evidence for a match advantage is weak. ARENA still leads. [Results](matches.csv) · [Pairs](pairs.csv) · [All games](games.txt)

**Next experiment.** Keep the four predicates fixed. Learn a second composition that distinguishes actions with useful future alternatives even when the current board lacks two playable endpoints. Compare an operator that conditions shared cells on changes observed after a response with the present count and shuffled response controls. Charge all offline continuations against the same budget. Require replication beyond the triggering boards before making a playing-strength claim.

## Reproduction

Use the same checkout and [earlier local prerequisites](../represent2/reproduce.md). Run from the root with Python 3.12 and offline Rust dependencies. The autonomous scorer and previous filter under work/represent2/renewal are local research assets. Neither the ARENA weights nor solver labels feed these fits. The earlier exclusion code uses identity keys. Keep all earlier inputs read-only. Existing outputs are compared before replacement or regenerated in ignored scratch.

```bash
export PYTHONPATH=scripts:neural
cargo build --release --locked --offline -j1 --example discover --example discover_chain \
  --example relations --example relations_horizon
nice -n 12 python3 scripts/discover.py
nice -n 12 python3 scripts/discover_train.py evidence
nice -n 12 python3 scripts/discover_train.py fit
shasum -a 256 -c results/discover/players.sha256
nice -n 12 python3 scripts/discover_exam.py matches proofs panels
nice -n 12 python3 scripts/discover_witness.py
nice -n 12 python3 scripts/discover_refute.py
python3 scripts/test_discover.py
cargo test --offline --release --locked -j1 --example discover --example discover_chain
cargo clippy --offline --release --locked -j1 --example discover --example discover_chain -- -D warnings
```

The [standalone audit](../../scripts/test_discover.py) also runs without local weights, skipping the action replay. With the local assets it checks all 647 recorded earlier-player choices in defeat witnesses and rechecks the 195 complete wins. The optional [browser test](../../scripts/discover_browser.py) uses local Chrome and Playwright. The previous study remains unchanged. No production or Arena player was installed.
