"""Exhaustively minimise live bit reads on the provable port range.

The secondary cost is for the uniform truth table. No positions are used.
"""

from functools import lru_cache
from learn import truth, triples, catalogue, out, load, write, bits
from transfer import pick


def minimise(w, domain):
    outputs = truth(w)

    @lru_cache(None)
    def solve(space):
        values = {outputs[j] for j in space}
        if len(values) == 1:
            return (0, 0, values.pop())
        plans = []
        for k in range(3):
            groups = [tuple(j for j in space if triples[j][k] == v) for v in range(2)]
            if not all(groups):
                continue
            a, b = map(solve, groups)
            plans.append(
                (1 + max(a[0], b[0]), len(space) + a[1] + b[1], [k, a[2], b[2]])
            )
        return min(plans, key=lambda t: t[:2])

    return solve(tuple(domain))


def run(tree, x):
    n = 0
    while type(tree) == list:
        n += 1
        tree = tree[1 + x[tree[0]]]
    return tree, n


def costs(g):
    rec = load(out / f"{g}-transfer.gz")
    totals = dict(saved=0, work=0, changes=0, caseCosts=[], shared=0, screened=0)
    for j, (s, ep) in enumerate(zip(rec["specs"], rec["episodes"])):
        ids = s["distinct"]
        original = pick(ep, range(5))
        cheap = pick(ep, ids)
        assert original[:2] == cheap[:2]
        totals["saved"] += 5 - len(ids)
        totals["work"] += 5
        totals["changes"] += s["arms"]["two"] != s["arms"]["reinvest"]
        totals["screened"] += int(original[1] != None)
        # How many decisions would an unsafe sibling update change on qualification roots?
        screen = load(out / f"{g}{s['history']}.gz")["batches"][2]
        table = truth(s["arms"]["all"])
        totals["shared"] += sum(
            table[bits(s, r["x"])] != truth(None)[bits(s, r["x"])] for r in screen
        )
        cases = []
        for w in [None] + catalogue:
            depth, n, tree = minimise(w, s["range"])
            expected = truth(w)
            for k in s["range"]:
                assert run(tree, triples[k])[0] == expected[k]
            cases.append(dict(tree=tree, depth=depth, total=n))
        totals["caseCosts"].append(cases)
    return totals


def source_effect():
    d = load(out / "source.gz")
    total = 0
    for s, r in zip(d["specs"], d["result"]["episodes"]):
        screen = load(out / f"source{s['history']}.gz")["batches"][2]
        table = truth(r["selected"])
        total += sum(
            table[bits(s, x["x"])] != truth(None)[bits(s, x["x"])] for x in screen
        )
    return total


if __name__ == "__main__":
    data = {g: costs(g) for g in "oc"}
    data["source"] = source_effect()
    write(out / "specialise.json", data)
    print("Source hypothetical changes", data["source"])
    for g in "oc":
        cases = data[g].pop("caseCosts")
        print(g, data[g], sum(c["depth"] for a in cases for c in a), len(cases) * 6 * 2)
        print(cases[0])
