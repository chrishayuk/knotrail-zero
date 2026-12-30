"""Transfer check on archived, held-out game streams. No solver input."""

from shared import lab, table, here
from connect import records
from compare import interval
from cross import data, novelty
from judge import panel, model
import numpy as np
import subprocess
import csv


def process(k):
    q, ids, y, opt = data(k, False)
    fresh = np.array(list(novelty(k)))
    votes = panel(q, model("cross", k))[0]
    rows = []
    for g, t, m, z, _, v, a in records(k):
        if g < 128:
            continue
        if not t:
            path = ""
        if len(m) > 1:
            rows.append((g, path, m, v, z))
        path += str(a)
    assert len(rows) == len(ids) == len(fresh)
    np.testing.assert_array_equal(ids, [r[0] for r in rows])
    scores = {
        name: np.where(votes[name], y[:, 1], y[:, 0])
        for name in ["proposal", "local", "global", "chain", "route", "compiled"]
    }
    for name, arm in [
        ("II", 8),
        ("atomic", 3 + k),
        ("invent", k),
        ("III", 6),
        ("atomic_vote", 7),
    ]:
        payload = "".join(f"0 0 {arm} {r[1]}\n" for r in rows)
        lines = subprocess.check_output(
            [lab / "c4"], text=True, input=payload
        ).splitlines()
        scores[name] = np.array(
            [
                v[list(m).index(int(line.split()[0]))]
                for (_, _, m, v, z), line in zip(rows, lines, strict=True)
            ]
        )
    t = np.array([len(r[1]) for r in rows])
    for segment, mask in [
        ("all", np.ones(len(ids), bool)),
        ("unseen", fresh),
        ("middle", fresh & (t >= 12) & (t <= 25)),
    ]:
        for name, x in scores.items():
            d = (x == opt).astype(int) - (scores["II"] == opt)
            yield [
                k,
                segment,
                name,
                int(mask.sum()),
                int((x[mask] == opt[mask]).sum()),
                *interval([d[mask & (ids == g)].mean() for g in np.unique(ids[mask])]),
            ]
    for name in ("local", "route", "compiled"):
        r = next(
            r
            for r in csv.DictReader((here.parent / "value/results/cross.csv").open())
            if r["fit"] == str(k)
            and r["cohort"] == "all"
            and r["policy"] == name
            and r["vs"] == "proposal"
        )
        assert int(r["agrees"]) == (scores[name] == opt).sum()


if __name__ == "__main__":
    rows = [row for k in range(3) for row in process(k)]
    table(
        "transfer.csv",
        "fit segment method n teacher_agreement delta_from_II low high",
        [r for r in rows if r[2] not in ("III", "atomic_vote")],
    )
    table(
        "votes.csv",
        "fit segment method n teacher_agreement delta_from_II low high",
        [r for r in rows if r[2] in ("III", "atomic_vote")],
    )
