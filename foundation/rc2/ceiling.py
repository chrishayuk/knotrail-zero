"""Scoring only. Outcomes classified by sign, ties allowed among all optimal actions."""

from results import *


def reflect(p):
    b = [""] * 7
    for i, m in enumerate(bytes.fromhex(p)):
        b[m] += "XO"[i % 2]
    return tuple(min(b, b[::-1]))


def summary():
    old = get("c-old.gz")
    alias = old["aliases"]

    def examine(rows):
        q = {}
        actions = [v[2] for v in rows]
        best = [max(y for y in z if y is not None) for z in actions]
        base = [v[2][v[1][alias[0]["A"]]] for v in rows]
        missed = [i for i, (a, t) in enumerate(zip(base, best)) if a != t]
        q.update(
            n=len(rows),
            winnable=best.count(1),
            draw=best.count(0),
            lost=best.count(-1),
            mistakes=len(missed),
            recoverable=sum(best[i] == 1 for i in missed),
            losingWins=sum(best[i] == 1 and base[i] == -1 for i in missed),
            alternatives=sum(sum(y == best[i] for y in actions[i]) for i in missed),
            legal=sum(sum(y != None for y in z) for z in actions),
        )
        for arm in alias[0]:
            counts = []
            for b in alias:
                answers = [v[2][v[1][b[arm]]] for v in rows]
                assert None not in answers
                right = [t == z for t, z in zip(answers, best)]
                counts.append(
                    [
                        100 * mean(right),
                        sum(right[i] for i in missed),
                        sum(
                            int(y == t and z != t)
                            for y, z, t in zip(base, answers, best)
                        ),
                        sum(int(y != 1 and z == 1) for y, z in zip(base, answers)),
                        sum(int(y == 1 and z != 1) for y, z in zip(base, answers)),
                    ]
                )
            q[arm] = [list(map(mean, zip(*counts))), counts]
        return q

    phases = [examine(get(f"c-exact{j}.gz")) for j in range(6)]
    train = set()
    for h in range(6):
        v = get(f"c-train{h}.gz")
        for ps in v["bands"] + [v["private"]]:
            for p in ps:
                k = reflect(p)
                assert k not in train
                train.add(k)
    seen = set(train)
    for group in [get("c-test0.gz"), get("c-test1.gz")] + get("c-solve.gz"):
        for p in group:
            k = reflect(p)
            assert k not in seen
            seen.add(k)
    historic = examine(old["rows"])
    excluded = [v for v in old["rows"] if reflect(v[0]) not in train]
    proof = get("c-proof.gz")
    aa = proof["aliases"]

    def outcomes(d, a):
        return [v[d[a]][1] for p, v in proof["rows"]]

    reference = outcomes(aa[0], "A")
    strategies = {}
    for a in aa[0]:
        data = []
        for d in aa:
            x = outcomes(d, a)
            data.append(
                [
                    x.count(1),
                    sum(s == 1 and b == 0 for s, b in zip(x, reference)),
                    sum(s == 0 and b == 1 for s, b in zip(x, reference)),
                    x.count(None),
                ]
            )
        strategies[a] = [list(map(mean, zip(*data))), data]
    put(
        "c-qualification.json",
        dict(
            phases=phases,
            historical=historic,
            unseen=examine(excluded),
            strategies=strategies,
        ),
    )
    for j, v in enumerate(phases):
        print(
            j,
            [
                v[k]
                for k in [
                    "n",
                    "mistakes",
                    "recoverable",
                    "alternatives",
                    "winnable",
                    "lost",
                ]
            ],
            round(v["select"][0][0], 2),
        )
    print("unseen", len(excluded))
    for a in alias[0]:
        print(a, [round(x, 2) for x in historic[a][0]], strategies.get(a, [[]])[0])


if __name__ == "__main__":
    summary()
