"""Reconstruct comparisons and paired outcomes independently from the decision log."""

from ledger import out, load, table
from judge import names, model
from compare import interval
import csv
import numpy as np


def rows(name):
    with (out / name).open() as f:
        return list(csv.DictReader(f))


def main():
    logs = load("trace.gz")
    f = rows("six.csv")
    checks = []
    for task in ["mixed", "six"]:
        for k in range(3):
            for p in model(task, k)["packs"]:
                assert (
                    np.shape(p["rules"]) == (24, 7)
                    and len(p["w"]) == 24
                    and len(p["bias"]) == 15
                )
                assert np.isfinite([p["cut"], *p["bias"], *p["w"]]).all()
        batch = [line.split() for line in logs if line.split()[0] == task]
        assert len(batch) == 6144
        assert [list(map(int, r[1:3])) for r in batch] == [
            [k, i] for k in range(3) for i in range(2048)
        ]
        votes = np.array([[int(a) for a in r[-1]] for r in batch], bool)
        assert not votes[:, 0].any() and votes[:, 10].all()
        a, b, opt = np.array([r[5:8] for r in batch], int).T
        assert np.all(opt >= np.maximum(a, b))
        outcomes = {
            name: np.where(x, b, a) for name, x in zip(names, votes.T, strict=True)
        }
        for row in f:
            if (
                row["training"] != task
                or row["policy"] not in names
                or row["vs"] not in names
            ):
                continue
            x = outcomes[row["policy"]]
            y = outcomes[row["vs"]]
            assert (x > y).sum() == int(row["improved"]) and (x < y).sum() == int(
                row["harmed"]
            )
            assert (x == opt).sum() == int(row["optimal"])
            d = (x == opt).astype(int) - (y == opt)
            assert interval(d.reshape(3, -1).mean(0).tolist()) == [
                float(row[key]) for key in ["delta", "low", "high"]
            ]
        for key in [
            "local",
            "global",
            "random",
            "route",
            "decline",
            "compiled",
            "nojudge",
            "prior",
            "located",
            "chain",
        ]:
            x = outcomes[key]
            assert (x > opt).sum() == 0
            checks.append(
                [
                    task,
                    key,
                    len(a),
                    int((a < opt).sum()),
                    int((b > a).sum()),
                    int(((a < opt) & (b == opt)).sum()),
                    int(((x == opt) & (a < opt)).sum()),
                    int(((x < opt) & (a == opt)).sum()),
                    int((votes[:, names.index(key)] == votes[:, 5]).sum()),
                ]
            )
        for r in [r for r in f if r["training"] == task and r["policy"].endswith("25")]:
            assert int(r["reads"]) == 1536
    table(
        "audit.csv",
        "training policy n wrong superior solvable repaired spoiled agree_decline",
        checks,
    )
    for k in range(3):
        for task in ["six", "mixed", "cross"]:
            cfg = model(task, k)
            assert all(
                r in [q for p in cfg["packs"][:4] for q in p["rules"]]
                for r in cfg["packs"][4]["rules"]
            )
    print(
        "Decision totals, outcomes, intervals, quarter budgets and compiled terms verified."
    )


if __name__ == "__main__":
    main()
