"""Choose repetition limits on development, then score frozen programmes."""

import json
import numpy as np
from compare import folder, table
from persistence import stream, learn
from extend import predict

programs = json.loads((folder / "layers.json").read_text())


def steps(data, p, blind=False):
    known = (data[0] != 0) & np.isin(np.arange(64), p["base"])
    first = predict(data, known, p["first"])
    known |= first
    yield known.copy()
    for _ in range(64):
        add = predict(data, known, p["first" if blind else "second"])
        if not add.any():
            return
        known |= add
        yield known.copy()
    raise AssertionError("no fixed point")


def report(dev, fresh):
    records = []
    for p in programs:
        for name, data in [("dev", dev), ("test", fresh)]:
            series = list(steps(data, p))
            feasible = []
            for cap in (0, 1, 2, 3, 64):
                mask = series[min(cap, len(series) - 1)]
                hits = int(mask.sum())
                errors = int((mask & data[1]).sum())
                if name == "dev" and not errors:
                    feasible.append((hits, -cap))
                records.append(
                    [
                        p["seed"],
                        name,
                        cap,
                        len(data[0]),
                        hits,
                        errors,
                        len(series) - 1,
                        int((mask & ~series[0]).sum()),
                    ]
                )
            if name == "dev":
                choice = -max(feasible)[1]
            else:
                print(
                    p["seed"],
                    "selected",
                    choice,
                    "increments",
                    np.diff([x.sum() for x in series]),
                )
            naive = list(steps(data, p, True))[-1]
            records.append(
                [
                    p["seed"],
                    name,
                    "blind",
                    len(data[0]),
                    naive.sum(),
                    (naive & data[1]).sum(),
                    "-",
                    "-",
                ]
            )
    table(
        "recursion.csv",
        "seed sample cap games predictions reversals productive_passes added",
        records,
    )


def evidence(fresh):
    rows = []
    for i, p in enumerate(programs):
        data = stream(p["seed"])
        prior = programs[i - 1]
        sites = np.isin(np.arange(64), prior["base"])
        reference = predict(fresh, sites, prior["first"])
        for n in [64, 128, 256, 512, 1024, 2048]:
            b, y = sample = tuple(x[:n] for x in data)
            new = ((b != 0).sum(axis=0) >= 100) & ~((b != 0) & y).any(axis=0)
            for mode, base, link in [
                ("restart", new, True),
                ("transferred", sites, True),
                ("no_links", sites, False),
            ]:
                fit = learn(sample, base, link)
                hits = predict(fresh, base, fit)
                exact = np.array_equal(sites, base) and sorted(fit) == sorted(
                    prior["first"]
                )
                rows.append(
                    [
                        p["seed"],
                        len(b),
                        mode,
                        base.sum(),
                        len(fit),
                        hits.sum(),
                        (hits & fresh[1]).sum(),
                        int(exact),
                        int(np.array_equal(hits, reference)),
                    ]
                )
            seen = sites | predict(sample, sites, prior["first"])
            second = learn(sample, seen, True)
            hits = predict(fresh, sites | reference, second)
            rows.append(
                [
                    p["seed"],
                    len(b),
                    "next",
                    sites.sum(),
                    len(second),
                    hits.sum(),
                    (hits & fresh[1]).sum(),
                    "-",
                    "-",
                ]
            )
    table(
        "evidence.csv",
        "seed eligible method sites rules extra changes exact_clauses same_predictions",
        rows,
    )


if __name__ == "__main__":
    dev = stream(672005)
    test = stream(672006)
    report(dev, test)
    evidence(test)
