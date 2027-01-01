from authority import apply_worker, out, g, lab, fit_all, context


def worker(labels):
    f = lab / ("receipt-" + g.digest(labels) + ".json")
    if not f.exists():
        r = apply_worker(labels)
        g.write(f, [labels, r, g.digest(r)])
    v, r, pin = g.load(f)
    assert labels == v and pin == g.digest(r)
    return r


def conflicts():
    evidence = []
    for h in range(6):
        rows = g.load(out / f"panel{h}.gz")
        signs = {}
        for j, (_, pairs) in enumerate(rows):
            for i, pair in enumerate(pairs):
                for seat, s in enumerate(pair):
                    if len(s) > 1 and s[0][1] != s[1][1]:
                        signs.setdefault(context(s[0]), {}).setdefault(
                            int(s[1][1] > s[0][1]), [j, i, seat]
                        )
        bad = sorted(i for i, z in signs.items() if len(z) > 1)
        record = dict(observed=len(signs), contradictory=len(bad))
        if bad:
            i = bad[0]
            test = worker([[i, 0], [i, 1]])
            assert test["selected"] == [] and test["values"] == [None] * 16
            record.update(cell=i, at=[signs[i][0], signs[i][1]], test=test)
        evidence.append(record)
    return evidence


if __name__ == "__main__":
    g.write(out / "conflicts.json", conflicts())
    result = fit_all(worker)
    g.write(out / "controllers.gz", result)
    g.write(
        out / "freeze.json",
        dict(pin=g.digest(result), source=g.digest(result["sources"])),
    )
    print("sealed", g.digest(result))
