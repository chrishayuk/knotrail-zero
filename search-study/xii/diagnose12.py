"""Historical challenge and post-freeze binary action ceiling."""

from xii import out, xi, route, inputs, pairs, read, put, record, cpu
from fit12 import names
from report12 import ci
from retest12 import folder


def prior_cases(g):
    if g == "o":
        roots = [[a, b] for _, a, b in read(xi / "address/end.json.gz")]
        raw = read(xi / "address/proof-11.gz")
        original = [
            [int(q[2 * raw["names"].index(k) + 1] == 1) for k in ["entry", "1"]]
            for _, q in raw["rows"]
        ]
    else:
        rows = [r.split() for r in (route / "term.txt").read_text().splitlines()[1:]]
        roots = [[int(r[1]), int(r[2])] for r in rows]
        original = [[int(r[i] == "W") for i in (4, 3, 5)] for r in rows]
    config = out / f"{g}-models9.txt"
    data = [
        list(map(int, v)) for v in inputs(g, 11, "history", config, body=pairs(roots))
    ]
    assert all(
        (v[:2] if g == "o" else v[:2] + v[-1:]) == z
        for v, z in zip(data, original, strict=True)
    )
    affected = [i for i, v in enumerate(data) if v[0] != v[1]]
    picked = [roots[i] for i in affected]
    import json

    detail = [
        json.loads(v) for v in inputs(g, 11, "inspect", config, body=pairs(picked))
    ]
    labels = names[:9] + (["legacy"] if g == "c" else [])
    put(
        out / f"{g}-history.gz",
        dict(names=labels, records=data, changed=affected, decisions=detail),
    )
    print(
        g,
        "historical affected",
        len(affected),
        [
            (k, sum(data[i][j] for i in affected), sum(v[j] for v in data))
            for j, k in enumerate(labels)
        ],
    )
    if g == "o":
        for i in [257, 5087, 6805]:
            print(i, data[i], detail[affected.index(i)][2])


def diagnostic(g):
    for d in (out, folder):
        data = read(d / (f"{g}-11-exam.gz" if d == out else f"{g}-exam.gz"))
        rows = read(d / f"{g}-roots.gz")
        oracle = inputs(g, 11, "oracle", out / f"{g}-models9.txt", body=pairs(rows))
        assert len(oracle) == len(rows)
        assert all(
            int(v) >= max(z[1][2], z[2][2])
            for z, v in zip(data["roots"], oracle, strict=True)
        )
        extra = [
            i
            for i, (z, v) in enumerate(zip(data["roots"], oracle))
            if not z[1][2] and not z[2][2] and int(v)
        ]
        s = dict(hybrid=extra, total=sum(map(int, oracle)))
        put(d / f"{g}-oracle.json", s)
        print(g, d.name, "hybrid", len(extra), "total", s["total"])
    t = read(out / f"{g}-11-exam.gz")["challenge"]
    print(
        "conditional hindsight optimal", sum(max(r[1][1], r[2][1]) == r[0] for r in t)
    )


def transfer():
    data = read(out / "transfer.gz")
    z = {}
    for m in data[0]:
        z[m] = dict(
            score=ci([a[m]["score"][0] for a in data]),
            vs_full=ci([a[m]["vs_full"][0] for a in data]),
            vs_half=ci([a[m]["vs_half"][0] for a in data]),
            paired_loss_delta=ci(
                [len(a[m]["lost"]) - len(a["full"]["lost"]) for a in data]
            ),
            strict=sum(a[m]["budgets"][0] for a in data),
            controlled=sum(a[m]["budgets"][2] for a in data),
            strong=sum(a[m]["stronger"] for a in data),
        )
    put(out / "transfer.json", z)
    print("transfer", z["consequence"])


if __name__ == "__main__":
    t = cpu()
    for g in ["o", "c"]:
        prior_cases(g)
        diagnostic(g)
    transfer()
    record("diagnostic", cpu() - t)
