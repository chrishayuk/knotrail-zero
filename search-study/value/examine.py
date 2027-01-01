"""Independent diagnostics for frozen proposals, reads and judgements."""

from ledger import previous, save, table, archive, load
from judge import model, action, panel, random_keys, names
from queries import Address, from_batch
from fetch import raw
from compare import interval, sym, options
from rounds import state, apply
from games import initial, replay
from late import values
from cross import data, novelty
from inspect_pair import witness
import numpy as np
import gzip
import random
import sys


def roots():
    rng = random.Random(686001)
    known = {sym(*state(b, 1)) for b in witness()}
    for name in ["practice-0", "practice-1", "practice-2", "repeat", "new"]:
        for p in (previous.out / f"{name}.txt").read_text().splitlines():
            b, s = replay(8, [-1 if a == 64 else a for a in bytes.fromhex(p)])
            known.add(sym(*state(b, s)))
    for k in range(3):
        for line in archive.prior.lines(f"experience-{k}.gz"):
            x, y = map(int, line.split()[2:4])
            if (x | y).bit_count() == 58:
                known.add(sym(x, y))
    boards = []
    paths = []
    while len(boards) < 2048:
        b = initial(8)
        s = 1
        path = []
        while len(b) < 58:
            legal = options(b, s)
            if legal:
                a = rng.choice(legal)
                apply(b, s, a)
            elif options(b, -s):
                a = 64
            else:
                break
            path.append(a)
            s = -s
        if len(b) != 58 or len(options(b, s)) < 2:
            continue
        pos = state(b, s)
        key = sym(*pos)
        if key in known:
            continue
        known.add(key)
        boards.append(pos)
        paths.append(bytes(path).hex())
    save("paths.txt", "".join(p + "\n" for p in paths))
    return boards


def rank(x):
    order = np.argsort(x, kind="stable")
    _, counts = np.unique(x, return_counts=True)
    inv = np.empty_like(x, dtype=float)
    inv[order] = np.repeat(counts.cumsum() - (counts - 1) / 2, counts)
    return inv


def auc(x, y):
    n = int(y.sum())
    return (rank(x)[y].sum() - n * (n + 1) / 2) / (n * (len(y) - n))


def plans(q, k, task, verify=False):
    cfg = model(task, k)
    v, c, s, r, b, e = panel(q, cfg)
    if verify:
        for name in names:
            assert np.array_equal(action(q, cfg, name), v[name]), name
    n = len(q.gap)
    for name, key in [
        ("value25", e.max(1)),
        ("uncertain25", -q.gap),
        ("random25", random_keys(q)[0]),
        ("risk25", r),
        ("better25", b),
    ]:
        use = np.zeros(n, bool)
        use[np.argsort(-key, kind="stable")[: n // 4]] = True
        v[name] = np.where(use, v["route"], v["prior"])
        c[name] = np.where(use, c["route"], -1)
    if task == "mixed":
        for name in ["route", "compiled"]:
            active = np.array(cfg["later"])[c[name]] > 0
            v["recheck_" + name] = np.where(active, v[name], v["prior"])
            c["recheck_" + name] = np.where(active, c[name], -1)
    return v, c, s, r, b, e


def cross():
    rows = []
    for k in range(3):
        q, ids, y, opt = data(k, False)
        v, c, *_ = plans(q, k, "cross", True)
        keep = np.array(list(novelty(k)))
        for tag, mask in [("all", np.ones(len(y), bool)), ("novel", keep)]:
            for name, swap in v.items():
                x = np.where(swap, y[:, 1], y[:, 0])
                for control in ["proposal", "local"]:
                    base = np.where(v[control], y[:, 1], y[:, 0])
                    diff = (x == opt).astype(int) - (base == opt)
                    rows.append(
                        [
                            k,
                            tag,
                            name,
                            control,
                            mask.sum(),
                            (c[name][mask] >= 0).sum(),
                            (x[mask] == opt[mask]).sum(),
                            (x[mask] > base[mask]).sum(),
                            (x[mask] < base[mask]).sum(),
                            *interval(
                                [
                                    diff[(ids == i) & mask].mean()
                                    for i in range(128, 192)
                                    if any((ids == i) & mask)
                                ]
                            ),
                        ]
                    )
    table(
        "cross.csv",
        "fit cohort policy vs n reads agrees better worse game_delta low high",
        rows,
    )


def exact(boards):
    binary = archive.call("inspect", raw(boards))
    save("values.gz", gzip.compress(binary, mtime=0))
    labels = []
    for line in load("values.gz"):
        w = list(map(int, line.split()))
        labels.append(dict(zip(w[::2], w[1::2], strict=True)))
    for i in range(0, len(boards), 37):
        x, y = boards[i]
        b = {j: 1 if x >> j & 1 else -1 for j in range(64) if (x | y) >> j & 1}
        assert values(8, b, 1, set(range(64)) - b.keys()) == labels[i]
    return labels


def study():
    boards = roots()
    queries = [from_batch(Address(k, boards)) for k in range(3)]
    planned = {
        task: [plans(q, k, task, True) for k, q in enumerate(queries)]
        for task in ["six", "mixed"]
    }
    labels = exact(boards)
    orig, alt, opt = np.array(
        [
            [
                [z[i], z[j], max(z.values())]
                for z, (i, j) in zip(labels, q.moves, strict=True)
            ]
            for q in queries
        ]
    ).transpose(2, 0, 1)
    scores = []
    tests = []
    change = []
    benefits = []
    traces = []
    for task, panels in planned.items():
        result = {}
        for name in panels[0][0]:
            swaps = np.array([v[name] for v, *_ in panels])
            result[name] = np.where(swaps, alt, orig)
        for name, x in result.items():
            targets = ["proposal"]
            if name in ["route", "decline", "compiled"]:
                targets += ["local", "random", "prior", "global"]
            if name == "route":
                targets += ["nojudge"]
            if name == "value25":
                targets += ["uncertain25", "random25", "risk25", "better25"]
            if name.startswith("recheck_"):
                targets.append(name.split("_")[1])
            if name == "compiled":
                targets.append("decline")
            for ref in targets:
                base = result[ref]
                diff = (x == opt).astype(int) - (base == opt)
                scores.append(
                    [
                        task,
                        name,
                        ref,
                        x.size,
                        sum((p[1][name] >= 0).sum() for p in panels),
                        sum(p[0][name].sum() for p in panels),
                        (x == opt).sum(),
                        (x > base).sum(),
                        (x < base).sum(),
                        *((x == opt).sum(1)),
                        *interval(diff.mean(0).tolist()),
                    ]
                )
        for k, (v, c, s, r, b, e) in enumerate(panels):
            q = queries[k]
            wrong = orig[k] < opt[k]
            superior = alt[k] > orig[k]
            for name, pred, truth in [
                ("risk", r, wrong),
                ("margin_risk", -q.gap, wrong),
                ("better", b, superior),
                ("margin_better", -q.gap, superior),
            ]:
                idx = np.argsort(-pred)[: len(q.gap) // 4]
                tests.append(
                    [
                        task,
                        k,
                        name,
                        len(q.gap),
                        truth.sum(),
                        auc(pred, truth),
                        truth[idx].sum(),
                    ]
                )
            base = result["prior"][k]
            for j, name in enumerate(
                ["local", "global", "located", "chain", "compiled", "route"]
            ):
                act = result[name][k]
                change.append(
                    [
                        task,
                        k,
                        name,
                        (act > base).sum(),
                        (act < base).sum(),
                        (v[name] != v["prior"]).sum(),
                        (c["route"] == j).sum(),
                        (v[name] != v["decline"]).sum(),
                    ]
                )
            path = e.max(1)
            for i, ix in enumerate(np.array_split(np.argsort(path), 4)):
                x = result["route"][k, ix]
                benefits.append(
                    [
                        task,
                        k,
                        i,
                        len(ix),
                        path[ix].mean(),
                        (x > base[ix]).sum(),
                        (x < base[ix]).sum(),
                        int((v["route"][ix] != v["prior"][ix]).sum()),
                    ]
                )
            for i in range(len(boards)):
                traces.append(
                    f"{task} {k} {i} {q.moves[i, 0]} {q.moves[i, 1]} {orig[k, i]} {alt[k, i]} {opt[k, i]} {r[i]:.9f} {b[i]:.9f} {path[i]:.9f} {c['route'][i]} "
                    + "".join(str(int(v[a][i])) for a in names)
                    + "\n"
                )
    table(
        "six.csv",
        "training policy vs n reads swaps optimal improved harmed fit0 fit1 fit2 delta low high",
        scores,
    )
    table("prediction.csv", "training fit target n cases auc top_quarter_hits", tests)
    table(
        "effects.csv",
        "training fit policy helped_prior hurt_prior switches selected differs_decline",
        change,
    )
    table(
        "quartile.csv",
        "training fit quartile n predicted better worse switches",
        benefits,
    )
    save("trace.gz", gzip.compress("".join(traces).encode(), mtime=0))


if __name__ == "__main__":
    if "cross" in sys.argv:
        cross()
    if "six" in sys.argv:
        study()
