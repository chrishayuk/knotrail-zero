# ABSTRACT · Same strategy, different columns

**An argument assembled from two earlier discoveries won a fresh position that no permutation of any retained whole plan could cover.** The supplied tactical operators account for much of the strength. A matched random bank was competitive on the small number of available wins. No new competitive qualification.

[Challenge the four strategies](Abstract.html) · [Executable notebook](Abstract.ipynb) · [Reproduction](RUN.md) · [Ceiling protocol](PLAN.md) · [Controls](CONTROL.md)

## One rule, two different bindings

In build 1, edge 10026729 enables argument 43. Training proof 8 supplied the beginning. Ending 0 came from other proofs, including proof 20. The compiler joins the follow-up move to a finish that threatens two different landings. Its new equality signature was absent from the extracted positive signatures in this history.

| Position | Start | Forced block | Follow-up | Winning alternatives |
|---|---:|---:|---:|---|
| Earlier 2,395 | 4 | 7 | 5 | 5 and 6 |
| Fresh 117 | 4 | 5 | 7 | 7 and 6 |

On either board, failing to block gives Zero a win on its second move. After the block and follow-up the opponent can cover only one finish. All 13 legal lines on each board win. The same edge also works on board 4,499. These are selected examples. Indices begin at zero, displayed columns at one.

On 117 the frozen student plays 7, a loss. Only 4 wins. Withdrawing 43 leaves 46, which reverses the priority of the two winning threats. Cutting 46 alone also preserves the win. Cutting both restores the original mistake. Historical replay restores the winning programme. This is redundancy in the ordering of a fork. The two orders are equivalent for victory on this board.

Board 4,640 is a contrasting dependency. A signature observed starting in 1 and 5 now starts in 6. Following a block in 6, Zero plays a quiet 4. It uses two winning squares stacked over column 5. All 48 lines win. Withdrawing either application 20 or ending 6 returns the losing 4 at the root. The unrelated cut leaves the strategy intact.

## ABSTRACT-001 · Bound the opportunity

Before induction we checked all 5,040 consistent renamings of all 1,267 QUIET arguments against the original 80 opportunities. The board and gravity stay fixed. All uses of a column move together including veto, action and defensive edge. Every legal reply must work. Allow earlier wins. Count distinct roots, since many assignments describe the same behaviour. The negative ceiling assumes hindsight over an alternative.

| Examination | Mistakes | Bounded opportunities | Whole plans with reflection | Any permutation | Constructive / veto |
|---|---:|---:|---:|---:|---:|
| Earlier 8,192 | 744 | 80 | 7 | 27 | 7 / 20 |
| Fresh 16,384 | 1,393 | 109 | 5 | 29 | 8 / 21 |

The second ceiling was computed after the freeze. None of the four demonstration boards admitted a whole-plan solution under these rules. This only rules out the specified language of substitution.

## ABSTRACT-002 to 006 · What was learned

Learn supplied the frozen REPRESENT graph f7718834. Both of its independent certificate tests accepted the same 13 immediate-win clauses. Zero converted their relative offsets to 69 distinct incidence lines. The resulting line set equals conventional geometry. The operational transfer is narrow. The shared clauses do not select a strategy. Dropping any one nonvertical clause leaves the same line set after deduplication. Dropping the sole vertical clause leaves 48 lines.

Humans supplied equality of column roles, gravity, the line compiler, forks, stacked threats, the conservative protection against opponent wins, one forcing prefix, the join and deterministic priorities. Zero extracted which columns coincide from training proof branches and which earlier endings could be reused. It found 180 signatures and generated 186 more by linking positive prefixes and endings across six histories, counting repeats across builds. A join shares the last attack and allows new equalities with finishing roles. Its first compatible ending wins when several kinds have the same equality pattern. This limits exploration. Zero did not induce the tactical grammar or independently rediscover the 13 clauses.

Core 0.10.2 stores acquired offsets, variable nodes, role references, examples, proof IDs, dependencies and application permissions. Experimental Learn 0.2.0-alpha.1 records origins, incomplete ancestry and private execution without promotion. Zero owns induction, binding, game verification and its native interpreter. No shared deployment contract changed.

Before play, the interpreter expands the graph to 7,497–23,835 candidate bindings per history. At play time it evaluates static line gaps and stack offsets for role assignments, including the supports needed by later placements. This is substantial work. There is no rollout, recursive game-tree traversal, opponent simulation or generated child board. A committed continuation reads the actual opponent column. The measured incremental matcher cost ranged from 25.5 to 66.2 µs per board in a single local CPU pass including Python conversion and controls, excluding the incumbent. A graph including the student uses about 7.6 MiB.

Across both examinations, an independent grid referee checked 53,845 distinct returned strategy claims, covering 582,272 winning lines. A diagnostic removed opponent-safety tests. Of 29,045 extra returned claims, 26,634 had a concrete failure. Some passed, indicating conservatism. These counts deduplicate identical board and action arguments. They do not prove all possible boards or all unselected bindings. No weakened claim was used in play.

## ABSTRACT-007 · Independent decisions

Fresh positions have 8–19 stones and multiple admissible actions. Known training identities, earlier diagnostic panels and reflections were excluded. Histories share the frozen student and may share ancestors. The 23 protected cases including 401 stayed out. The solver graded after the freeze and supplied no training or execution labels.

| Mechanism | Changes | Improved | Worse | Distinct improved boards |
|---|---:|---:|---:|---:|
| QUIET | 112 | 0 | 0 | 0 |
| Short endings only | 1,686 | 0 | 0 | 0 |
| Training columns and mirrors | 1,929 | 1 | 0 | 1 |
| Rebound observed signatures | 4,186 | 41 | 0 | 12 |
| With new combinations | 5,436 | 49 | 0 | 12 |

The first three count columns pool 98,304 build-position pairs. Of 49 gains, 43 reached a winning move and six reached a draw. Only 16 had a committed winning strategy, across four distinct boards. The other 33 followed a veto. The eight extra improvements from composition occurred on boards another history could already improve. Mean move accuracy changed from 91.498% to 91.548%. On the earlier panel, 75 grade improvements covered 22 distinct roots including nine constructive wins and thirteen veto cases.

The post hoc positive-only control is decisive for interpretation. Exhausting the supplied short positive grammar found only four additional winning roots. Matching the number of bindings, ending class, length and role count with random equality signatures found 17 winning instances across builds versus 16 acquired. There was one random draw per build. This offers no evidence of superior signature selection. It does not test the veto policy or competitive strength.

On the previously exposed 19,071, all six experimental banks choose the losing 4, dropping the earlier QUIET warning. Even if given 3 and the reply 4, each chooses 4 again and loses. The new bank is a separate challenger. Retention across generations remains unresolved.

## ABSTRACT-008 · Complete games

320 new ten-stone continuations from previously exposed eight-stone parents, both colours, two panels with distinct six-stone origins, six histories. Average histories before computing t intervals over paired openings. All 19,200 games passed independent replay.

| Against frozen student | Score | Nominal paired 95% interval |
|---|---:|---:|
| QUIET or endings only | 50.00% | No observed variation |
| Fixed training columns and mirrors | 50.12% | 49.95–50.28% |
| Rebound | 50.34% | 49.96–50.72% |
| Rebound plus composition | 50.34% | 49.96–50.72% |

The combined arm recorded 1,798 wins, 270 draws and 1,772 losses. It changed 526 of 32,536 decisions. The two primary panels scored 50.16% and 50.52%. Both lower endpoints missed 50%. The control without new combinations produced the same opening-paired scores. Cold graph execution matched all 32,536 recorded primary decisions and continuation tokens. No ARENA examination, promotion, website or video change. The 607 reserved groups remain outside this campaign.

**Next question.** How many missed wins require different follow-ups for different defences after a quiet move? Measure that opportunity before growing the short forcing grammar. Check every new root against the union of the old and new players' certified strategies.
