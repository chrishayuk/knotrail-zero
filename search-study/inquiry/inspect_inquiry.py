"""Reconstruct only the frozen control games and intervene after play."""

from evidence import read, save, archive, table
from queries import from_batch, pairs, Address, choose, names, models, key_for, decide
from diagnose import states
from fetch import raw, evaluate
from lazy import rays
from score import atoms
from acquire import proposals
import numpy as np
import gzip
import json


def sample():
    cases = {}
    for h in range(4):
        for k in range(3):
            for line in read(f"games-{h}-{k}.gz"):
                idx, arm, seat, _, path = line.split()
                if arm != "0":
                    continue
                for t, us, x, y, ms, a in states(path, int(seat))[0]:
                    if len(ms) > 1:
                        cases.setdefault((x, y), (idx, path[: 2 * t], us, k, a))
    return cases


def trace(row, pos, rule):
    op, g, locator, t, d, j, r = map(int, rule)

    def hit(i, p):
        return (int(row[i]) >> int(p)) & 1

    def first(p, dir, i):
        y, x = divmod(p, 8)
        dy, dx = rays[dir]
        while True:
            x += dx
            y += dy
            if not 0 <= x < 8 or not 0 <= y < 8:
                return None
            if hit(i, x + 8 * y):
                return x + 8 * y

    if not hit(g, pos):
        return [pos], 0
    p = first(pos, d, locator)
    if p is None:
        return [pos], 0
    v = first(p, r, j)
    if v is None:
        return [pos, p], 0
    return [pos, p, v], hit(t, v if op == 3 else p)


def check(q, b, k):
    old = proposals(k)[:96]
    for new, op in [(0, 0), (1, 2), (2, 4), (5, 6)]:
        old[:, 0] = op
        v = evaluate(b.data, old)[pairs(b)].astype(int)
        rule = old[:, :7].copy()
        rule[:, 0] = new
        assert np.array_equal(v[:, 1] - v[:, 0], q.ask(rule))
    for op in [3, 4]:
        rules = np.array(models("othello", k)["chain"]["rules"])
        rules[:, 0] = op
        out = q.ask(rules)
        for i in range(0, len(b.field), 17):
            a, c = map(int, q.moves[i])
            assert list(out[i]) == [
                64 * (trace(b.field[i], c, r)[1] - trace(b.field[i], a, r)[1])
                for r in rules
            ]


def explain(b, q, k, votes, labels, cases):
    cfg = models("othello", k)["chain"]
    rules = np.array(cfg["rules"])
    x = q.ask(rules)
    rules[:, 0] = 4
    y = q.ask(rules)
    rules[:, 0] = 3
    w = np.array(cfg["w"])
    group = np.searchsorted(cfg["cuts"], q.gap) * 8 + q.heads.astype(int) @ np.array(
        [1, 2, 4]
    )
    total = np.array(cfg["prior"])[group] + x @ w / 64
    assert np.array_equal(total > cfg["cut"], votes[7])
    for i in np.where(votes[7] != votes[8])[0]:
        start = int(votes[7, i])
        a, c = map(int, q.moves[i])
        flip = labels[i][c] - labels[i][a]
        if not flip:
            continue
        for j in np.flatnonzero(x[i] != y[i]):
            alt = total[i] + w[j] * (int(y[i, j]) - int(x[i, j])) / 64
            if (alt > cfg["cut"]) == bool(start):
                continue
            rule = rules[j].tolist()
            g, locator, t, u = [atoms[rule[z]] for z in [1, 2, 3, 5]]
            route = [trace(b.field[i], p, rule) for p in [a, c]]
            if not any(len(set(path)) == 3 for path, _ in route):
                continue
            key = ("gain" if flip * (2 * start - 1) > 0 else "loss") + (
                "-distinct" if len({rule[z] for z in [1, 2, 3, 5]}) == 4 else "-shared"
            )
            yield (
                key,
                dict(
                    history=k,
                    source=list(cases.values())[i],
                    board=list(cases)[i],
                    moves=[a, c],
                    wdl=labels[i],
                    rule=rule,
                    index=int(j),
                    terms=[g, locator, t, u],
                    paths=route,
                    weight=w[j],
                    score=total[i],
                    changed=alt,
                    cut=cfg["cut"],
                    chosen=[a, c][start],
                ),
            )


def main():
    cases = sample()
    data = archive.call("inspect", raw(cases))
    save("outcomes.gz", gzip.compress(data, mtime=0))
    labels = []
    for line in data.splitlines():
        w = list(map(int, line.split()))
        labels.append(dict(zip(w[::2], w[1::2], strict=True)))
    rows = []
    demo = {}
    for k in range(3):
        b = Address(k, list(cases))
        q = from_batch(b)
        check(q, b, k)
        assert all(
            list(y) == list(b.moves[s]) for s, y in zip(b.slices(), labels, strict=True)
        )
        vals = np.array(
            [
                [y[a], y[c], max(y.values())]
                for (a, c), y in zip(q.moves, labels, strict=True)
            ]
        )
        orig, other, opt = vals.T
        votes = choose(q, "othello", k)
        for key, p in explain(b, q, k, votes, labels, cases):
            demo.setdefault(key, p)
        for i, name in enumerate(names):
            readout = (
                np.zeros(len(vals), bool)
                if name in ["frozen", "prior"]
                else decide(q, models("othello", k)[key_for(name)], name)[0]
            )
            for j in [0] + ({4: [2, 9, 10], 7: [8]}.get(i, [])):
                current, base = [np.where(votes[a], other, orig) for a in [i, j]]
                rows.append(
                    [
                        k,
                        name,
                        names[j],
                        len(vals),
                        readout.sum(),
                        (base == opt).sum(),
                        (current == opt).sum(),
                        (np.maximum(orig, other) == opt).sum(),
                        (votes[i] != votes[j]).sum(),
                        (current > base).sum(),
                        (current < base).sum(),
                        ((current == opt) & (base < opt)).sum(),
                        ((current < opt) & (base == opt)).sum(),
                    ]
                )
        print(k, len(vals), list(demo), flush=True)
    table(
        "late.csv",
        "fit arm versus n lookups previous correct possible changes better worse restored lost",
        rows,
    )
    save(
        "trace.json",
        json.dumps(
            {
                key: demo[f"{key}-{kind}"]
                for key, kind in [("gain", "shared"), ("loss", "distinct")]
            },
            indent=2,
        )
        + "\n",
    )
    save("interventions.json", json.dumps(demo, indent=2) + "\n")


if __name__ == "__main__":
    main()
