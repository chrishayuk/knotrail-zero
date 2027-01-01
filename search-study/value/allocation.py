"""Exact matching of pack multiplicities, plus a solver-side opportunity audit."""

from ledger import out, load, save, table
from judge import model, panel, payload, random_keys
from queries import Address, from_batch
from games import replay
from rounds import state
from compare import interval
import numpy as np
import json


def read_cases():
    boards = []
    for path in (out / "paths.txt").read_text().splitlines():
        b, s = replay(8, [-1 if a == 64 else a for a in bytes.fromhex(path)])
        boards.append(state(b, s))
    y = []
    for line in load("values.gz"):
        row = list(map(int, line.split()))
        y.append(dict(zip(row[::2], row[1::2], strict=True)))
    assert len(boards) == len(y) == 2048
    return boards, y


def comparison(q, cfg):
    v, c, s, r, b, e = panel(q, cfg)
    direct = c["route"]
    rand = random_keys(q)[0]
    path = direct.copy()
    path[np.argsort(rand, kind="stable")] = np.sort(direct)
    ix = np.argsort(-e.max(1), kind="stable")[: len(q.gap) // 4]
    selected = np.full(len(path), -1)
    selected[ix] = direct[ix]
    choices = {"full": direct, "shuffled": path, "quarter": selected}
    for tag, key in [("margin", -q.gap), ("random", rand)]:
        allocation = np.full(len(path), -1)
        for j in range(4):
            pool = np.where(direct == j)[0]
            top = pool[np.argsort(-key[pool], kind="stable")[: sum(selected == j)]]
            allocation[top] = j
        choices[tag] = allocation
    result = {}
    for name, ids in choices.items():
        which = "full" if name in ("full", "shuffled") else "quarter"
        assert np.array_equal(np.sort(ids), np.sort(choices[which]))
        votes = v["prior"].copy()
        for j in range(4):
            mask = ids == j
            if mask.any():
                votes[mask] = payload(q, cfg, j, mask) > cfg["packs"][j]["cut"]
                assert np.array_equal(votes[mask], s[mask, j])
        result[name] = votes
    return v, c, s, e, result, choices


def main():
    boards, y = read_cases()
    delta = []
    upper = []
    examples = {}
    for task in ["six", "mixed"]:
        outcomes = []
        for k in range(3):
            q = from_batch(Address(k, boards))
            cfg = model(task, k)
            v, c, s, e, result, choices = comparison(q, cfg)
            a, b, opt = np.array(
                [
                    [z[i], z[j], max(z.values())]
                    for z, (i, j) in zip(y, q.moves, strict=True)
                ]
            ).T
            prior = np.where(v["prior"], b, a)
            actual = np.where(v["route"], b, a)
            avail = np.where(s[:, :4], b[:, None], a[:, None])
            oracle = np.maximum(prior, avail.max(1))
            candidate = np.maximum(a, b)
            conflict = s[:, :4].any(1) & ~s[:, :4].all(1)
            upper.append(
                [
                    task,
                    k,
                    len(a),
                    (a == opt).sum(),
                    (candidate == opt).sum(),
                    (prior == opt).sum(),
                    (oracle == opt).sum(),
                    (actual == opt).sum(),
                    (actual > prior).sum(),
                    (actual < prior).sum(),
                    conflict.sum(),
                    (conflict & (a != b)).sum(),
                    (conflict & (actual > prior)).sum(),
                    (conflict & (actual < prior)).sum(),
                ]
            )
            outcomes.append(
                {
                    name: (np.where(sw, b, a) == opt).astype(int)
                    for name, sw in result.items()
                }
            )
            if task == "six":
                for j in np.flatnonzero(
                    conflict & (a != b) & (v["prior"] == 0) & v["decline"]
                ):
                    key = "repair" if b[j] > a[j] else "damage"
                    examples.setdefault(
                        key,
                        dict(
                            history=k,
                            row=int(j),
                            path=(out / "paths.txt").read_text().splitlines()[j],
                            proposals=q.moves[j].tolist(),
                            outcomes=y[j],
                            estimated=e[j].tolist(),
                            selected=int(c["route"][j]),
                            votes=s[j, :4].astype(int).tolist(),
                        ),
                    )
        for name, control in [
            ("full", "shuffled"),
            ("quarter", "margin"),
            ("quarter", "random"),
        ]:
            first = np.array([x[name] for x in outcomes])
            second = np.array([x[control] for x in outcomes])
            delta.append(
                [
                    task,
                    name,
                    control,
                    first.size,
                    first.sum(),
                    second.sum(),
                    *interval((first - second).mean(0).tolist()),
                ]
            )
    table(
        "matched.csv",
        "fit budget control n optimal control_optimal delta low high",
        delta,
    )
    table(
        "opportunity.csv",
        "fit history n original top_two prior oracle route better worse conflicts relevant helps hurts",
        upper,
    )
    save("examples.json", json.dumps(examples, indent=2) + "\n")


if __name__ == "__main__":
    main()
