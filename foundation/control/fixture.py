"""Share only training data, with no assessment paths, labels or controls."""

from authority import g, out, context, attrs, bindings, expr, probe
from collections import defaultdict


def development():
    reports = []
    sample = None
    for h in range(6):
        cells = defaultdict(list)
        by_fit = defaultdict(list)
        rows = g.load(out / f"panel{h}.gz")
        for j, (root, pairs) in enumerate(rows):
            for i, pair in enumerate(pairs):
                for seat, s in enumerate(pair):
                    if len(s) < 2:
                        continue
                    z = s[1][1] - s[0][1]
                    k = context(s[0])
                    cells[k].append(z)
                    by_fit[i, k].append(z)

        def counts(d):
            return dict(
                non_neutral=sum(any(v) for v in d.values()),
                conflicts=sum(min(v) < 0 < max(v) for v in d.values()),
            )

        reports.append(dict(by_fit=counts(by_fit), combined=counts(cells)))
        if h == 0:
            conflict = g.load(out / "conflicts.json")[h]
            observations = bindings.copy()
            examples = []
            for j, i, seat in conflict["at"]:
                root, pairs = rows[j]
                s = pairs[i][seat]
                a = attrs(context(s[0]))
                z = s[1][1] - s[0][1]
                observations.append([a, expr, 14 if z > 0 else 20])
                examples.append(
                    dict(
                        opening=j,
                        fit=i,
                        seat=seat,
                        features=s[0][3:7],
                        incumbent=s[0][1],
                        changed=s[1][1],
                    )
                )
            sample = dict(
                examples=examples,
                fit=dict(op="fit", observations=observations, search="exhaustive"),
                predict=dict(
                    op="predict", pin=conflict["test"]["pin"], queries=[[a, probe]]
                ),
                expected="inconsistent",
            )
    return dict(first_use=reports, development=sample)


if __name__ == "__main__":
    d = development()
    g.write(out / "development.json", d)
    print(d)
