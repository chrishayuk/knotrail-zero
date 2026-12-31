"""Paired clock comparisons, never using a charged search twice."""

from results import *
import subprocess

scratch = Path("work/rc2")
scratch.mkdir(parents=True, exist_ok=True)
exe = scratch / "rays"
subprocess.run(
    ["rustc", "--edition=2021", "-O", p.parent / "novel/independent.rs", "-o", exe],
    check=True,
)
checks = []
repeat = "--repeat" in sys.argv
starts = get("repeat.gz" if repeat else "bank.gz")
first = 256 if repeat else 0
data = [v for j in range(first, first + len(starts), 16) for v in get(f"bank-{j}.gz")]
results = {}
for a in ["0", "1", "5", "7"]:
    times = [[], []]
    pairs = []
    for root, row in zip(starts, data, strict=True):
        checks.append("R " + root)
        pairs.append([t[1] for t in row[a]])
        for seat, (path, v, log) in enumerate(row[a]):
            checks.append(f"G {path} {v*(-1)**seat}")
            credit = [0, 0]
            for k, (n, cost, t, mode, us) in enumerate(log):
                if path[k * 2 : k * 2 + 2] == "40":
                    assert not n and not t
                    continue
                side = k % 2
                own = int(side != seat)
                assert mode in ([0] if own else [1, 6] if a == "7" else [int(a)])
                credit[side] = 800 + (
                    credit[side]
                    if not own and a in ["5", "7"]
                    else min(0, credit[side])
                )
                assert us == max(1, int(min(5000, credit[side])))
                credit[side] -= t
                times[own].append((t, n))
    value = {"score": ci(map(point, pairs))}
    for name, s in zip(["player", "base"], times):
        value[name] = dict(
            us=mean(z[0] for z in s),
            cpu=sum(z[0] for z in s) / 1e6,
            investigated=sum(z[1] > 0 for z in s),
            n=len(s),
        )
    for b in ["0", "1", "7"]:
        ref = [[z[1] for z in row[b]] for row in data]
        value[b] = dict(
            delta=ci(point(x) - point(y) for x, y in zip(pairs, ref)),
            gain=sum(
                v == 1 and w != 1 for x, y in zip(pairs, ref) for v, w in zip(x, y)
            ),
            loss=sum(
                v != 1 and w == 1 for x, y in zip(pairs, ref) for v, w in zip(x, y)
            ),
        )
    print(a, value)
    results[a] = value
subprocess.run([exe], input="\n".join(checks) + "\n", text=True, check=True)
put("rep-credit.json" if repeat else "credit.json", results)
