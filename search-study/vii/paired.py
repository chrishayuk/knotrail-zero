"""Same teachers, fresh openings. No training or solver calls."""

import gzip
import sys
from pathlib import Path
from statistics import mean
from math import comb

sys.path.insert(0, "search-study/vi")
from data import read, put, key, out
from measure import interval
from examine import samples, play
from confirm import matches

dest = Path("search-study/vii/results")
scratch = Path("work/vii")
dest.mkdir(exist_ok=True)
scratch.mkdir(parents=True, exist_ok=True)


def policies(h):
    base = out / "confirm"
    fits = {m: read(base / f"h{h}-{m}.gz") for m in ("P", "C", "prior", "A", "B")}
    old = fits["C"][0]["terms"]
    assert [r[1:] for r in old] == [r[1:] for r in fits["prior"][-1]["terms"]]
    terms = {m: fits[m][2]["terms"] for m in ("P", "C", "A", "B")}
    assert not fits["P"][0]["terms"]
    assert fits["C"][0]["terms"] == old == terms["C"][: len(old)]
    assert all(r[3:5] == [-1, 0] for seq in terms.values() for r in seq)
    terms["P+"] = old + terms["P"]
    terms["C-"] = [r[:-1] + [0] for r in old] + terms["C"][len(old) :]
    for m in ("C", "P+"):
        assert len(set(r[0] for r in terms[m])) == len(terms[m])
    return terms


def excluded():
    used = set()
    for sub, n in [("", 12), ("confirm", 36), ("payback", 48)]:
        for k in range(n):
            for stem in ["past", "later"] if sub != "payback" else ["teacher"]:
                with gzip.open(out / sub / f"{stem}-{k}.gz") as f:
                    for line in f:
                        a, b = line.split(maxsplit=4)[2:4]
                        used.add(key(int(a), int(b)))
    for file in [
        out / "opening.json.gz",
        *out.glob("*/o-*.gz"),
        *out.rglob("end.json.gz"),
    ]:
        for _, a, b in read(file):
            used.add(key(a, b))
    return used


def play_all():
    seen = excluded()
    print("excluded", len(seen), flush=True)
    costs = []
    for h in range(36):
        roots = samples(False, 128, 67001001 + h, seen)
        put(dest / f"o-{h}.gz", roots)
        items = policies(h)
        cost = scratch / f"cpu-{h}.json"
        if not (dest / f"games-{h}.gz").exists() or not cost.exists():
            usage = play(h, items, dest, roots, list(items), 67010001 + 256 * h)
            if not cost.exists():
                put(cost, usage)
        costs.append(read(cost))
        print("finished", h, flush=True)
    if not (dest / "cpu.json").exists():
        put(dest / "cpu.json", costs)
    matches(dest, 36)


def summarise(fresh):
    d = read((dest if fresh else out / "confirm") / "margins.json.gz")

    def panel(m):
        return [
            100
            * mean(
                0.5 if v == 0 else float(v > 0)
                for v in d[str(h)][m if fresh else m + ".2"]
            )
            for h in range(36)
        ]

    scores = {
        m: panel(m)
        for m in (
            ["P", "C", "A", "B", "P+", "C-"] if fresh else ["P", "C", "A", "B", "S"]
        )
    }
    contrasts = {
        "P-C": "P C",
        "P-A": "P A",
        "C-B": "C B",
        "priority interaction": "P A B C",
        "B-A": "B A",
    }
    if fresh:
        contrasts.update(
            {
                "P-C-": "P C-",
                "P+-C": "P+ C",
                "P+-P": "P+ P",
                "C-C-": "C C-",
                "weight interaction": "C C- P P+",
            }
        )
    else:
        contrasts.update({"P-S": "P S"})
    print(
        "fresh" if fresh else "historical",
        {m: round(mean(v), 4) for m, v in scores.items()},
    )
    estimates = {}
    for label, pairs in contrasts.items():
        delta = [
            sum(v * (1 if i % 2 == 0 else -1) for i, v in enumerate(z))
            for z in zip(*(scores[m] for m in pairs.split()), strict=True)
        ]
        summary = []
        for group in (delta, delta[:18], delta[18:]):
            pos = sum(v > 0 for v in group)
            neg = sum(v < 0 for v in group)
            n = pos + neg
            sign = min(1, 2 * sum(comb(n, k) for k in range(min(pos, neg) + 1)) / 2**n)
            summary.append(
                dict(pp=interval(group), positive=pos, negative=neg, sign_p=sign)
            )
        print(label, [r["pp"] for r in summary], summary[0]["positive"])
        estimates[label] = summary
    if not fresh:
        assert (
            estimates["P-C"][0]["pp"]
            == read(out / "confirm/comparisons.json.gz")["P.2-C.2"][2]["learner_panel"]
        )
    put(
        dest / ("fresh.json" if fresh else "archive.json"),
        dict(scores=scores, contrasts=estimates),
    )


if __name__ == "__main__":
    summarise(False)
    if "play" in sys.argv:
        play_all()
    if "check" in sys.argv:
        matches(dest, 36)
    if (dest / "margins.json.gz").exists():
        summarise(True)
