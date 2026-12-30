"""Separately compiled fixtures. Import X and XI helpers without writing their records."""

from pathlib import Path
import sys, json, subprocess

sys.path.insert(0, "search-study/xi")
from lattice import offer, read, put, out as xi, write_panel, cpu, sha
from xi_learn import restrict
from xi_fresh import prior

out = Path("search-study/xii/results")
work = Path("work/xii")
route = Path("results/route")
fixed = "mean 1 -1 0\nmean 1 -1 1\n"


def engine(g, h=11):
    f = work / f"panel-{h}"
    if g == "o" and not f.exists():
        base, b, _, _ = offer(h, 7)
        address = offer(11, 7)[1]
        assert address[0][1:] == [7, 24, -1, 0, -9488]
        write_panel(h + 1, dict(off=base, on=restrict(base, address, 1), group=[]), f)
    return [str(work / g / "run"), str(f)]


def inputs(g, h, cmd, *args, body=""):
    exe, p = engine(g, h)
    return subprocess.check_output(
        [exe, cmd, p, *map(str, args)], input=body, text=True
    ).splitlines()


def pairs(rows):
    return "".join(f"{a} {b}\n" for a, b, *_ in rows)


def baseline():
    file = work / "base.txt"
    file.write_text(fixed)
    p = read(xi / "address/proof-11.gz")
    rows = [[a, b] for _, a, b in read(xi / "address/end.json.gz")]
    gold = [
        "".join(str(int(z[2 * p["names"].index(k) + 1] == 1)) for k in ("entry", "1"))
        for _, z in p["rows"]
    ]
    data = inputs("o", 11, "history", file, body=pairs(rows))
    assert data == gold
    print("Othello exact", len(rows), flush=True)
    q = [r.split() for r in (route / "term.txt").read_text().splitlines()[1:]]
    labels = ["".join(str(int(r[i] == "W")) for i in (4, 3, 5)) for r in q]
    data = inputs("c", 11, "history", file, body=pairs([r[1:3] for r in q]))
    assert data == labels
    print("C4 exact", len(q), flush=True)
    put(out / "replay.json", dict(othello=sha("".join(gold).encode()), connect=labels))


def exclude(g):
    if g == "c":
        return {
            (int(a), int(b))
            for f in ("term.txt", "disagreements.txt")
            for _, a, b, *_ in (
                s.split() for s in (route / f).read_text().splitlines()[1:]
            )
        }
    rows = {
        (a, b)
        for d in (xi, xi / "stress", xi / "address", xi / "autonomous")
        for f in [d / "end.json.gz", *d.glob("direct-*.gz"), *d.glob("starts.gz")]
        for _, a, b in read(f)
    }
    return rows


def generate(g, kind, n, seed, prior_set):
    a = work / "blocked"
    b = work / "visited"
    a.write_text(pairs(sorted(prior_set)))
    raw = inputs(g, 11, kind, seed, n, a, b)
    records = []
    for line in raw:
        left, right, path, *extra = line.split(" ", 3)
        row = [int(left), int(right), path]
        if extra:
            u, v, x = extra[0].split(" ", 2)
            x, z = x.split("] [")
            row.extend([int(u), int(v), json.loads(x + "]"), json.loads("[" + z)])
        records.append(row)
    visited = [list(map(int, l.split())) for l in b.read_text().splitlines()]
    prior_set.update(map(tuple, visited))
    return records, visited


def train():
    for g in ("o", "c"):
        seen = exclude(g)
        for i in range(3):
            f = out / f"{g}-train{i}.gz"
            t = cpu()
            if not f.exists():
                r, v = generate(g, "train", 768, 140000000 + 100 * ord(g) + i, seen)
                put(f, dict(rows=r, visited=v))
            else:
                seen.update(map(tuple, read(f)["visited"]))
            record(g + "-train" + str(i), cpu() - t)


def record(k, u):
    print(k, round(u, 3), flush=True)
    f = out / f"{k}-cpu.json"
    if not f.exists():
        put(f, u)


if __name__ == "__main__":
    baseline()
    train()
