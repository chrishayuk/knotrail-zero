"""Held-out 401 diagnostic. Reads graph rows and reconstructs the teacher's refutation."""

from common4 import *
from collections import defaultdict

root = "154005545443333"
assert group(root) in blocked


def run():
    xs = [xrow(root, i, 3) for i in (3, 4)]
    attribution = []
    for h in range(6):
        receipt = read(O / f"graphs{h}.gz")["deep"]
        db = H / f"deep{h}.db"
        spec = call("export", db, receipt["pin"])["models"]["old"]
        a, b = call("walk", db, receipt["pin"], [dict(x=x, name="old") for x in xs])
        assert [a["values"], b["values"]] == [reference(spec, x) for x in xs]
        contrib = []
        for i, s in enumerate(spec.splitlines()[1:]):
            delta = a["values"][i] - b["values"][i]
            if not delta:
                continue
            v = list(map(int, s.split()))[1:]
            j = 0
            while True:
                k, t, r, _ = v[4 * j : 4 * j + 4]
                assert k >= 0
                if (xs[0][k] <= t) != (xs[1][k] <= t):
                    break
                j = j + 1 if xs[0][k] <= t else r
            contrib.append([i, k, t, delta])
        assert sum(x[3] for x in contrib) == a["sum"] - b["sum"] > 0
        attribution.append(dict(scores=[a["sum"], b["sum"]], trees=contrib))
    with pipe([J / "trace"]) as ask:

        def evaluate(d, p):
            return list(map(int, ask(f"{d} {p}")[:7]))

        depth = [evaluate(d, root) for d in range(1, 13)]
        # Construct a certificate by following the teacher and expanding ALL opposing replies.
        proof = {}

        def visit(p, d, attack):
            s = replay(pack(p))
            legal = moves(s)
            if not legal:
                assert not attack and margin(s) < 0
                return
            assert d >= 0
            if attack:
                chosen = arg(evaluate(max(1, d), p))
                assert chosen in legal
                proof[p] = chosen
                visit(p + str(chosen), d - 1, False)
            else:
                for a in legal:
                    visit(p + str(a), d - 1, True)

        visit(root + "3", 12, True)
    write(
        L / "401.gz",
        dict(features=xs, attribution=attribution, depth=depth, proof=proof),
    )
    counts = defaultdict(int)
    for r in attribution:
        for i, k, t, d in r["trees"]:
            counts[k] += d
    print(
        "max extra moves",
        max(map(len, proof)) - len(root),
        "nodes",
        len(proof),
        "scores",
        [x["scores"] for x in attribution],
    )
    print("first split contribution", sorted(counts.items(), key=lambda x: x[1]))
    print(
        "expanded differences",
        [
            (i, x, y)
            for i, (x, y) in enumerate(zip(xrow(root, 3, 4), xrow(root, 4, 4)))
            if i >= 188 and x != y
        ],
    )


if __name__ == "__main__":
    run()
