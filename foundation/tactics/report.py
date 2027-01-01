"""Paired analysis without learned code or training dependencies."""

from pathlib import Path
import sys, json, statistics, math, gzip
from collections import Counter

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "disagree"))
from audit8 import data, signature, get as old, prev
from audit import key, score
from statistics import mean

home = Path(__file__).resolve().parent


def bank(s):
    return json.loads(gzip.decompress((home / "results" / f"{s}.gz").read_bytes()))


modes = [
    "priority",
    "fresh",
    "positive",
    "negative",
    "frequency",
    "random",
    "short",
    "compose",
]


def avg(xs):
    return {k: mean(x[k] for x in xs) for k in sorted(set().union(*xs))}


def ci(l):
    v = list(l)
    t = {6: 2.571, 160: 1.975, 320: 1.968}[len(v)]
    w = t * statistics.stdev(v) / math.sqrt(len(v))
    return [round(y, 5) for y in (mean(v), mean(v) - w, mean(v) + w)]


def report():
    prior = data()
    out = {}
    for tag in ["fresh", "past"]:
        if tag == "fresh":
            grades = {int(k): v for k, v in bank("grades").items()}
        else:
            grades = {i: v[2] for i, v in enumerate(prior)}
        rows = []
        for h in range(6):
            rules = bank(f"pin{h}")["uses"]
            c = Counter()
            for j, (a, v, hits) in enumerate(bank(f"{tag}{h}")):
                if not hits:
                    assert set(v) == {str(a)}
                    continue
                y = grades[j]
                top = max(x for x in y if x is not None)
                pos = set()
                neg = set()
                joined = set()
                hot = []
                for idx, s in hits:
                    word, flags, *_ = rules[idx]
                    m = int(s[0])
                    assert y[m] == (1 if len(s) % 2 else -1), (tag, h, j, y, s)
                    if flags & 1:
                        (pos if len(s) % 2 else neg).add(m)
                        if m == a and len(s) % 2 == 0:
                            hot.append(len(s))
                    if flags & 8:
                        joined.add(m)
                if hot:
                    c["denied" + str(min(hot))] += 1
                c["joined"] += bool(joined)
                c["extra"] += bool(joined and not pos)
                c["extraWin"] += bool(joined and not pos and y[a] < 1)
                c["proved"] += bool(pos)
                c["available"] += bool(pos and y[a] < 1)
                c["denied"] += a in neg
                c["unavoidable"] += a in neg and top == -1
                c["opportunity"] += a in neg and top > -1
                for k, m in zip(modes, map(int, v), strict=True):
                    c[k + "Changes"] += m != a
                    c[k + "Gain"] += y[m] > y[a]
                    c[k + "Loss"] += y[m] < y[a]
                    c[k + "Win"] += y[m] == 1 > y[a]
                    c[k + "Optimal"] += y[m] == top > y[a]
                    c[k + "Score"] += y[m] - y[a]
            rows.append(c)
        out[tag] = dict(mean=avg(rows), fits=rows)
    roots = bank("match")
    previous = old("dev-roots") + old("hold-roots")
    assert (
        len(set(key(p[:6]) for p in previous + roots)) == len(roots + previous) == 704
    )
    assert all(key(p[:6]) % 2 for p in roots)
    raw = [bank("games" + str(i)) for i in range(6)]
    res = {}
    for k in modes:
        a = [score(x[k]) for x in raw]
        both = list(map(mean, zip(*a, strict=True)))
        counter = Counter()
        for g in raw:
            for pair in g[k]:
                for j, (s, y, rec) in enumerate(pair):
                    counter[str(y)] += 1
                    for d, (m, plan) in zip(s[j::2], rec, strict=True):
                        counter["turns"] += 1
                        counter["redirect"] += m != int(d)
                        counter["plan"] += bool(plan)
        res[k] = dict(
            paired=ci(both),
            first=ci(both[:160]),
            second=ci(both[160:]),
            fits=ci(map(mean, a)),
            designated=[mean(a[0][:160]), mean(a[0][160:])],
            games=counter,
        )
    out["games"] = res
    out["diverge"] = sum(
        x != y
        for g in raw
        for r, s in zip(g["priority"], g["fresh"])
        for (x, *_), (y, *_) in zip(r, s)
    )
    return out


if __name__ == "__main__":
    d = report()
    file = home / "results/summary.json"
    text = json.dumps(d, sort_keys=True, indent=2) + "\n"
    if "--record" in sys.argv:
        file.write_text(text)
    else:
        assert text == file.read_text()
    for t in ("fresh", "past"):
        print(t, d[t]["mean"])
    print(d["games"]["priority"], d["diverge"])
