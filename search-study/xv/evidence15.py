"""Collect six-empty paired outcomes. Exact values are reserved for assessment."""

import sys, json, subprocess
from pathlib import Path

sys.path.insert(0, "search-study/xiv")
from common14 import (
    out as xiv,
    read,
    put,
    old,
    previous,
    policy,
    signature,
    pairs,
    cpu,
    canonical,
)
from learn13 import offer, restrict, write_panel, fixed, save, sha
from qualify14 import initial, tasks
from extra14 import extend, new_terms
from test13 import prior, exclude

work = Path("work/xv")
out = Path("search-study/xv/results")
out.mkdir(exist_ok=True, parents=True)
families = ["add", "restore", "othello"]


def receipt(key, t):
    d = cpu() - t
    f = out / (key + "-cpu.json")
    if not f.exists():
        put(f, d)
    print(key, round(d, 3), flush=True)


def blocked(g):
    if g == "c":
        seen = initial()
        for k, i, _ in tasks():
            extend(seen, read(xiv / f"{k}-{i}.gz"))
        for k in sorted(new_terms()):
            extend(seen, read(xiv / f"extra-{k}.gz"))
        for i in (0, 1):
            extend(seen, read(xiv / f"allocation-{i}.gz"))
        return seen
    seen = prior()
    seen.update(canonical(g, a, b) for a, b in exclude(g))
    for j in range(3):
        seen.update(map(tuple, read(previous / f"o-train{j}.gz")["visited"]))
    for d, sets in [
        (previous, ["roots", "games", "challenge"]),
        (previous / "replication", ["roots", "games"]),
    ]:
        for name in sets:
            seen.update(canonical("o", *r[:2]) for r in read(d / f"o-{name}.gz"))
    for i in range(2):
        for group in read(old / f"o-{i}-input.gz").values():
            seen.update(canonical("o", *r[:2]) for r in group)
    return seen


def panel(key):
    if not key.startswith("O"):
        return "c", key
    h, i = map(int, key[1:].split("-"))
    entry, offers, *_ = offer(h, 7)
    file = work / key
    write_panel(
        h + 1, dict(entry=entry, on=restrict(entry, offers, 1 << i), group=[]), file
    )
    return "o", file


def run(task, key, *args, body=""):
    g, p = panel(key)
    return subprocess.check_output(
        [work / g / "run", task, p, *map(str, args)], input=body, text=True
    ).splitlines()


def evaluate(key, rows, task="inspect", cfg=None):
    v = list(
        map(json.loads, run(task, key, cfg or xiv / "frozen.txt", body=pairs(rows)))
    )
    assert len(v) == len(rows)
    return v


class Sample:
    def __init__(self, g):
        self.g = g
        self.seen = blocked(g)
        self.file = work / "blocked"
        self.file.write_text(pairs(sorted(self.seen)))

    def include(self, rows):
        seen = set(map(tuple, rows))
        assert len(seen) == len(rows) and not self.seen & seen
        self.seen.update(seen)
        with self.file.open("a") as f:
            f.write(pairs(rows))

    def get(self, key, mode, n, seed):
        path = work / "visits"
        raw = run(mode, key, seed, n, self.file, path)
        rows = []
        for line in raw:
            a, b, h, *tail = line.split(" ", 3)
            row = [int(a), int(b), h]
            if mode == "train":
                x, y, tail = tail[0].split(" ", 2)
                row.extend([int(x), int(y), json.loads(tail[tail.index("] [") + 2 :])])
                assert len(row[-1]) == 12
            rows.append(row)
        visits = [tuple(map(int, r.split())) for r in path.read_text().splitlines()]
        roots = {canonical(self.g, *r[:2]) for r in rows}
        assert n == len(rows) == len(roots) and roots <= set(visits)
        self.include(visits)
        return rows, visits


def screen():
    info = read(xiv / "screen.json")
    prior_terms = list(info["fixtures"].values()) + list(new_terms().values())
    banned = {signature(v["term"]) for v in prior_terms} | {
        signature(t) for s in [1, 2, 3, 101] for t in policy(s, "restore")
    }
    selected = []
    for s in [102, 103]:
        rows = policy(s, "restore")
        counts = info["counts"][f"{s}-restore"]
        indices = []
        for j in sorted(range(len(rows)), key=lambda i: -counts[i]):
            sig = signature(rows[j])
            if sig in banned:
                continue
            banned.add(sig)
            indices.append(j)
            if len(indices) == 3:
                break
        assert len(indices) == 3 and counts[indices[-1]] > 0
        selected.extend(
            f"{s}-restore-{j}-" + "-".join(map(str, indices)) for j in indices
        )
    return dict(add=sorted(new_terms()), restore=sorted(selected))


def ot_screen(sampler):
    rows, _ = sampler.get("O0-0", "roots", 2048, 190000000)
    put(out / "screen.gz", rows)
    save(work / "fixed", "\n".join(fixed) + "\n")
    keys = []
    counts = {}
    for h in range(6):
        for j in range(8):
            key = f"O{h}-{j}"
            v = evaluate(key, rows, cfg=work / "fixed")
            counts[key] = sum(bool(r[0]) for r in v)
            if counts[key] >= 16:
                keys.append(key)
                break
    put(out / "othello.json", counts)
    print(counts, flush=True)
    assert 0 < len(keys) <= 6
    return keys


def main():
    t = cpu()
    offers = screen()
    for g in "oc":
        sampler = Sample(g)
        if g == "o":
            offers["othello"] = ot_screen(sampler)
        for j, kind in enumerate(families):
            if (kind == "othello") != (g == "o"):
                continue
            for i in (0, 1):
                for k, key in enumerate(offers[kind]):
                    f = out / f"teach-{i}-{key}.gz"
                    if f.exists():
                        sampler.include(read(f)["visits"])
                        continue
                    rows, visits = sampler.get(
                        key, "train", 64, 191000000 + 1000 * j + 100 * i + k
                    )
                    traces = evaluate(key, rows)
                    assert all(
                        len(r[0]) == 38 and r[1][:2] == v[3:5]
                        for r, v in zip(traces, rows, strict=True)
                    )
                    put(
                        f,
                        dict(
                            rows=rows, visits=visits, scores=[r[2][7:9] for r in traces]
                        ),
                    )
    put(out / "offers.json", offers)
    put(
        out / "teach-lock.json",
        {f.name: sha(f.read_bytes()) for f in out.glob("teach-*.gz")},
    )
    receipt("evidence", t)


if __name__ == "__main__":
    main()
