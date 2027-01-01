# Can Zero learn to find a refutation?

**Yes against random replies, with a stronger simple control.** On two
new panels of 2,048 six-empty Othello roots, one learned opponent line
exposed 60 and 44.3 additional failures of A on average versus one
matched random line. The paired 95% intervals were [26, 93.3] and
[10.7, 78]. The extra guarantees recovered by switching to B averaged
+7 [1.7, 13] then 0 [−5, 5]. That downstream advantage failed replication.
An existing VALUE fit 1 opponent found more refutations on both panels.

[Registered comparison](PROTOCOL.md) · [Results by fit](results/report.json) ·
[Learned programs](results/frozen.json) · [Verification](results/verified.json)

## Held-out results

All methods start from A's 1,369 guaranteed victories on 4,096 roots.
B alone gains 60 and loses 61. Counts below are changes from A,
aggregated over the two panels. Triples refer to separate training
histories. Each saw the same A and B policies. The uncertainty estimates
resample boards, averaging matched effects over histories within each board.

| Method | Guaranteed wins gained | Lost |
|---|---:|---:|
| Learned root choice, no rollouts | 22 / 38 / 27 | 20 / 33 / 29 |
| Single compiled local program, no rollouts | 31 / 28 / 19 | 35 / 20 / 31 |
| One random attempt | 17 | 0 |
| One learned attempt | 23 / 25 / 24 | 0 |
| One VALUE fit 1 attempt | 25 | 0 |
| Two random attempts | 25 | 0 |
| Two learned attempts | 29 / 30 / 30 | 0 |
| Four random attempts | 40 | 0 |
| Four learned attempts | 36 / 40 / 37 | 0 |
| Original eight-pair strict comparison | 48 | 0 |

A single learned attempt used about 1.49 simulated lines per root on
average, as B was consulted only after A failed. Four attempts averaged
5.82 lines, versus 16 for the strict comparison. Replay, graph lookup
and opponent inference also cost work. No equal-CPU speedup is claimed.
At four attempts two learned fits solved all three withheld illustrations,
63, 98 and 111. None did with one. Two compiled fits solved the illustrations
while losing earlier capabilities elsewhere.

## Method and guarantee

Reused the [coexistence](../coexist/README.md) root selector. Inlined
A and B plus the learned local selector into one decision program over
the two original VALUE offers. Each compiled choice was checked against
the interpreted program during assessment. This is compilation of
existing decisions, not a new search-free discovery.

For each independent training history the Learn consumer made ten private
proposals using only sampled evidence. At each eligible opponent turn
on an A trajectory it compared two distinct legal replies using six
paired continuations. A draw or opponent win counts as successful
refutation. No guarantee labels entered training. A trial at inference
samples reply pairs along a line. Random takes the first, learned can
override it. A switch requires both a legal terminal non-win for A
and one paired B win. Trials stop at the first switch. The same policy
is committed from the original root through termination.

If A is guaranteed to win, no legal counterexample can exist. Its
guaranteed wins therefore survive this gate. A forecast, timeout, partial
line, illegal reply, off-policy action or different revision is insufficient.
A witness against A leaves B's guarantee unknown. The independent verifier
establishes that separately. This argument does not protect draws,
margins or general language predictions.

## Learn coordination and scope

Keep graphs and rejected entries retained, nomination eligibility separate
from use, and trial evidence separate from the root commitment. The
published Learn 0.1.0 API records observations, evidence and qualification.
This research adapter owns the domain verifier and exercise records.
Each panel stores move histories including passes, traces, paired trials
and policy proofs. The corresponding ledger binds the ordered A/B
revision pins and fitted model identities to the protocol and panel digest.
Each letter is the actual committed branch, even if first moves coincide.
An absent B trace means it was never consulted. The compiled comparison
is a distinct executable and has its own proof streams. No shared API
or production change. The external validity of this contract is open.

## Recheck

Use the [Foundation 2 setup](../two/README.md), Python 3.12, NumPy 2.4.2
and the native Othello players. Run at low priority in a free worker slot.

```sh
(cd foundation/refute && shasum -a 256 -c SHA256SUMS)
for phase in learn panel score recheck; do
  nice -n 17 python3 "foundation/refute/$phase.py" || exit 1
done
```

The graph exports were frozen in 59d5ed2d before the panels were generated.
The score script uses stored traces. Recheck compiles independent Rust rules
for 20,495 proof streams and 30,394 distinct terminal lines, replays 826
grant records against the native policies and exercises malformed evidence.
Recorded CPU for training, panel generation and recheck was 8.72, 42.39
and 3.11 seconds respectively. No additional workers or deployment required.
