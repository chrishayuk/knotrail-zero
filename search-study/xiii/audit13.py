"""Independent endgame verification and tree replay."""

from learn13 import (
    read,
    out,
    previous,
    receipt,
    cpu,
    predict,
    tags,
    offer,
)
from audit12 import truth, canonical
from xii import exclude
from branches import batch
from statistics import mean


def test(g):
    seen = set()
    for i in range(2):
        for group in read(out / f"{g}-{i}-input.gz").values():
            for row in group:
                k = canonical(g, *row[:2])
                assert k not in seen
                seen.add(k)
    assert not seen.intersection(canonical(g, *r) for r in exclude(g))
    for j in range(3):
        assert not seen.intersection(
            map(tuple, read(previous / f"{g}-train{j}.gz")["visited"])
        )
    for d, sets in [
        (previous, ["roots", "games", "challenge"]),
        (previous / "replication", ["roots", "games"]),
    ]:
        for name in sets:
            assert not seen.intersection(
                canonical(g, *r[:2]) for r in read(d / f"{g}-{name}.gz")
            )
    trees = read(out / f"{g}-learn.gz")["models"]
    other = read(out / ("o-learn.gz" if g == "c" else "c-learn.gz"))["models"]
    counter = 0
    for i in range(2):
        data = read(out / f"{g}-{i}-out.gz")
        states = read(out / f"{g}-{i}-input.gz")
        for group in ["challenge", "roots"]:
            for k, (row, (f, m, v, *z), proof) in enumerate(
                zip(
                    states[group],
                    data[group]["trace"],
                    data[group]["proof"],
                    strict=True,
                )
            ):
                if group == "challenge" or k % 128 == 0:
                    y = truth(g, row)
                    assert max(y.values()) == proof[0] and all(
                        y[a] == b for a, b, w in proof[1:]
                    )
                    counter += 1
                assert (
                    m[0] == max(z, key=lambda t: t[1])[0]
                    and m[1] == max(z, key=lambda t: t[2])[0]
                )
                if not f:
                    assert len(set(m)) == 1
                    continue
                for col, (family, tag) in enumerate(
                    [(trees, t) for t in tags] + [(other, "expanded")]
                ):
                    r = [predict(tree[tag], f) for tree in family]
                    assert abs(mean(r) - v[5 + col]) < 1e-12
                    assert all(
                        abs(a - b) < 1e-12
                        for a, b in zip(r, v[10 + 3 * col : 13 + 3 * col], strict=True)
                    )
                    assert m[5 + col] == m[int(mean(r) > 0)]
                    if tag == "expanded" and col == 2:
                        assert m[9] == m[int(min(r) > 0)] and v[9] == int(
                            min(r) > 0
                        ) - int(max(r) < 0)
        # The original independent XII engine uses the same endpoint policies.
        from xii import inputs, pairs
        import json

        cfg = previous / f"{g}-models9.txt"
        for kind, mode in [("roots", "proof"), ("games", "play")]:
            replay = inputs(g, 11, mode, cfg, body=pairs(states[kind]))
            width = 6 if mode == "proof" else 5
            expected = data[kind]["proof"] if mode == "proof" else data[kind]
            assert [json.loads(v)[:width] for v in replay] == [
                r[:width] for r in expected
            ]
    print(g, "disjoint", len(seen), "independent exact roots", counter, flush=True)


def sequential():
    for h in range(3):
        s = read(out / f"series-{h}.gz")
        terms = offer(h, 0)[0]
        from splice import append

        players = {"entry": terms}
        for j, v in enumerate(s["slots"]):
            assert v == offer(h, j)[1][0]
            terms = append(terms, [v[1:4] + [v[-1]]])
            players[j] = terms
        for i in range(2):
            rows = read(out / f"o-{i}-input.gz")["roots"]
            raw, _ = batch(h, players, "prove", [r[:2] for r in rows])
            for z, line in zip(s["tests"][i]["roots"], raw, strict=True):
                x = list(map(int, line.split("|")[1].split()))
                assert [(v[0], bool(v[2])) for v in z[1:12]] == [
                    (m, w == 1) for m, w in zip(x[::2], x[1::2])
                ]
        print("history", h, "all eleven baseline prefixes match", flush=True)


if __name__ == "__main__":
    t = cpu()
    for g in "oc":
        test(g)
    sequential()
    receipt("audit", cpu() - t)
