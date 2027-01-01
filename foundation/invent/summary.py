"""Paired opening and conditional fit uncertainty. No model selection."""

from statistics import mean, stdev
from math import sqrt
from audit import population, load, out, json


def ci(v):
    m = mean(v)
    h = {6: 2.571, 128: 1.979, 256: 1.970}[len(v)] * stdev(v) / sqrt(len(v))
    return [round(a, 5) for a in [m, m - h, m + h]]


def pair(x):
    return (2 + x[0][1] + x[1][1]) * 25


def summarise(g, cue, mode, rows):
    aliases = load(out / f"{g}-index.json")["aliases"][cue::2]
    names = list(aliases[0])
    raw = [[pair(t) for t in row[mode]] for row in rows[:256]]
    sets = [
        set(i for i, row in enumerate(rows[256:]) if row[mode][j][1])
        for j in range(len(raw[0]))
    ]
    scores = {arm: [[r[a[arm]] for r in raw] for a in aliases] for arm in names}
    scores["random"] = [
        [mean(scores["fixed" + str(k)][h][j] for k in range(5)) for j in range(256)]
        for h in range(6)
    ]
    result = {}
    for arm, x in scores.items():

        def contrast(ref):
            v = [[i - j for i, j in zip(xx, yy)] for xx, yy in zip(x, scores[ref])]
            d = list(map(mean, zip(*v)))
            return dict(
                openings=ci(d),
                fits=ci(list(map(mean, v))),
                panels=[ci(d[:128]), ci(d[128:])],
            )

        xs = list(map(mean, zip(*x)))
        data = dict(
            score=ci(xs),
            panels=[mean(xs[:128]), mean(xs[128:])],
            fits=list(map(mean, x)),
            vs={k: contrast(k) for k in ("before", "order", "A", "random", "two")},
        )
        if arm != "random":
            win = [sets[a[arm]] for a in aliases]
            base = [sets[a["before"]] for a in aliases]
            data.update(
                wins=[len(w) for w in win],
                retained=[len(w & b) for w, b in zip(win, base)],
                gains=[sorted(w - b) for w, b in zip(win, base)],
                losses=[sorted(b - w) for w, b in zip(win, base)],
            )
        else:
            for k in ["wins", "gains", "losses"]:
                data[k] = [
                    mean(
                        (len if k != "wins" else int)(result["fixed" + str(i)][k][h])
                        for i in range(5)
                    )
                    for h in range(6)
                ]
        result[arm] = data
    assert result["A"]["score"] == [50, 50, 50]
    return result


def compute():
    report = {}
    for g in "oc":
        rows = population(g)
        for cue in [0, 1]:
            for mode in ("once", "repeat"):
                report[g + str(cue) + mode] = summarise(g, cue, mode, rows)
    return report


if __name__ == "__main__":
    report = compute()
    text = json.dumps(report, sort_keys=True, separators=(",", ":"))
    path = out / "summary.json"
    if path.exists():
        assert path.read_text() == text
    else:
        path.write_text(text)
    for key, d in report.items():
        print(
            key,
            " ".join(
                a + " %.2f" % d[a]["score"][0]
                for a in (
                    "A",
                    "B",
                    "before",
                    "apply",
                    "first",
                    "all",
                    "random",
                    "growth",
                    "two",
                    "reinvest",
                )
            ),
        )
        if key.endswith("repeat"):
            a = d["apply"]
            print(a["vs"]["before"], a["wins"], a["gains"], a["losses"])
