"""On positions where the original graph actually moved, who avoids its mistakes?"""

from report import *


def timeline():
    a = get("teacher")
    look = get("reached")
    rows = []
    for p, pair in zip(a["roots"], a["games"]["direct"], strict=True):
        for seat, (s, y) in enumerate(pair):
            for i in range(seat, len(s), 2):
                path = p + s[:i]
                labels, ten, deep = look[path]
                best = max(v for v in labels if v is not None)
                m = int(s[i])
                assert labels[m] is not None
                rows.append((path, labels, best, m, ten, deep, y))
    assert set(r[0] for r in rows) == set(look)
    return rows


def tally(rows, candidates, teacher):
    c = Counter()
    for (p, v, b, a, t, d, y), m in zip(rows, candidates, strict=True):
        assert v[m] is not None
        c["n"] += 1
        c["old"] += v[a] == b
        c["correct"] += v[m] == b
        c["gross"] += v[a] != b == v[m]
        c["loss"] += v[a] == b != v[m]
        c["missed_win"] += b == 1 and v[m] != 1
        c["rerouted"] += a != m
        if teacher is not None:
            z = d if teacher == 5 else t
            c["available"] += v[a] != b == v[z]
            c["realised"] += v[a] != b == v[z] == v[m]
            c["agreed"] += m == z
    return dict(c)


def summary():
    data = timeline()
    res = {}
    for name, idx in [
        ("all", range(len(data))),
        ("middle", [i for i, r in enumerate(data) if 8 <= len(r[0]) <= 19]),
    ]:
        rows = [data[i] for i in idx]
        bank = {
            k: tally(rows, [r[m] for r in rows], None)
            for k, m in [("old", 3), ("teacher10", 4), ("teacher12", 5)]
        }
        for k, t in [
            ("ten", 4),
            ("deep", 5),
            ("same", 4),
            ("narrow", 4),
            ("guided", None),
            ("high", None),
        ]:
            results = []
            for h in range(6):
                choices = get("replay" + str(h))[k]
                assert len(choices) == len(data)
                results.append(tally(rows, [choices[i] for i in idx], t))
            bank[k] = {a: mean(z[a] for z in results) for a in results[0]}
        res[name] = bank
    return res


if __name__ == "__main__":
    report = summary()
    path = root / "paths.json"
    if path.exists():
        assert json.loads(path.read_text()) == report
    else:
        path.write_text(json.dumps(report, indent=2) + "\n")
    print("Paired comparisons on actual play", report["all"]["old"]["n"])
