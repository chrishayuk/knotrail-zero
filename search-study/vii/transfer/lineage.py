"""Post-lock, trace all fourteen ancestors and intervene on direct children."""

from fit import dest, root, lab, read, put, sha
from promote import methods, route
from screen_parents import source
from examine import batch


def trace(h):
    donor = source(h)
    pool = read(dest / f"order{h}.json")["pool"]
    records = []
    models = {}
    for record in read(root.parent / "results/certified.json"):
        if record["h"] != h:
            continue
        node = record["node"]
        i = next(k for k in pool if donor[k][0] == node)
        assert donor[i][1:4] == record["tag"]
        for m in methods[2:-1]:
            hist = read(dest / f"r-{h}-{m}.gz")["hist"]
            terms = hist[-1]["terms"]
            assert terms[i][1:4] == record["tag"] and terms[i][5] == 0
            name = f"{m}.{node}"
            slots = [
                [j, a, b]
                for j in [1, 2, 3]
                for a, b, g in route(h, m, j, hist[1])
                if g == i
            ]
            offers = [
                [j, a, b, w]
                for j in [1, 2, 3]
                for a, b, g, w in hist[j + 1]["offer"]
                if g == i
            ]
            links = [j for j, t in enumerate(terms) if t[0] < 4000 and t[3] == i]
            assert all(terms[j][4] == terms[i][0] for j in links)
            records.append(
                dict(
                    h=h,
                    node=node,
                    index=i,
                    arm=m,
                    slots=slots,
                    offers=offers,
                    children=[terms[j] for j in links],
                )
            )
            if links:
                models[m] = terms
                for action in ["release", "mute"]:
                    copy = [t[:] for t in terms]
                    for j in links:
                        if action == "mute":
                            copy[j][-1] = 0
                        else:
                            copy[j][3:5] = [-1, 0]
                    models[f"{name}.{action}"] = copy
    return records, models


def audit(h, rows, models):
    if not models:
        return [0, 0, 0]
    folder = dest / "r"
    original = read(folder / f"proof-{h}.gz")
    raw, cost = batch(
        h, models, "prove", [(a, b) for _, a, b in read(folder / "end.json.gz")]
    )
    by_name = {m: [] for m in models}
    for (tr, ref), line in zip(original["rows"], raw, strict=True):
        left, right = line.split("|")
        assert list(map(int, left.split())) == tr
        truth = dict(zip(tr[::2], tr[1::2]))
        outcomes = list(map(int, right.split()))
        assert len(outcomes) == len(models) * 2
        for j, m in enumerate(models):
            pair = outcomes[2 * j : 2 * j + 2]
            if m in original["names"]:
                k = original["names"].index(m)
                assert pair == ref[2 * k : 2 * k + 2]
            assert -1 <= pair[1] <= truth[pair[0]]
            by_name[m].append(pair)
    put(folder / f"links-{h}.gz", by_name)
    for row in rows:
        if not row["children"]:
            continue
        m = row["arm"]
        for action in ["release", "mute"]:
            edit = by_name[f"{m}.{row['node']}.{action}"]
            pairs = list(zip(by_name[m], edit, strict=True))
            row[action] = dict(
                changed=[j for j, (t, u) in enumerate(pairs) if t[0] != u[0]],
                needs=[j for j, (t, u) in enumerate(pairs) if t[1] == 1 and u[1] != 1],
                hurts=[j for j, (t, u) in enumerate(pairs) if t[1] != 1 and u[1] == 1],
            )
    return cost


if __name__ == "__main__":
    lock = read(dest / "r-lock.json")
    assert len(lock) == 120
    for f, digest in lock.items():
        assert sha((dest / f).read_bytes()) == digest
    allrows = []
    costs = []
    for h in range(12):
        records, models = trace(h)
        costs.append(audit(h, records, models))
        allrows.extend(records)
    assert len(allrows) == 14 * 7
    put(dest / "r/lineage.gz", allrows)
    if not (lab / "lineage-usage.json").exists():
        put(lab / "lineage-usage.json", costs)
    for field in ("slots", "offers", "children"):
        alive = [r for r in allrows if r[field]]
        print(
            field,
            sum(len(r[field]) for r in alive),
            len(alive),
            len({(r["h"], r["node"]) for r in alive}),
        )
    for r in alive:
        print(
            r["h"],
            r["node"],
            r["arm"],
            len(r["children"]),
            [[len(v) for v in r[m].values()] for m in ["release", "mute"]],
        )
