import sys, json, subprocess
from pathlib import Path

sys.path.insert(0, "search-study/xiii")
from learn13 import read, put, previous, pairs, cpu as cpu
from xii import exclude
from audit12 import canonical

work = Path("work/xiv")
out = Path("search-study/xiv/results")
out.mkdir(exist_ok=True, parents=True)
old = Path("search-study/xiii/results")
training = (1, 2, 3)
held = (101, 102, 103)


def run(*args, body=""):
    return subprocess.check_output(
        [work / "run", *map(str, args)], text=True, input=body
    )


def policy(s, kind):
    name = "400-early" if kind == "add" else "100-reference"
    rows = Path(f"results/route/players/{s}-{name}.zero").read_text().splitlines()
    assert rows[0] == "regions-v1 l0" and all(
        r.startswith("move-term ") for r in rows[1:]
    )
    return rows[1:]


def signature(row):
    p = [tuple(map(int, k.split(","))) for k in row.split()[3:]]
    return min(tuple(sorted((a, b * m, c) for a, b, c in p)) for m in (-1, 1))


def prior():
    seen = {canonical("c", *v) for v in exclude("c")}
    for j in range(3):
        seen.update(map(tuple, read(previous / f"c-train{j}.gz")["visited"]))
        for group in read(old / f"c-{j}-input.gz").values():
            seen.update(canonical("c", *r[:2]) for r in group)
    for d, sets in [
        (previous, ["roots", "games", "challenge"]),
        (previous / "replication", ["roots", "games"]),
    ]:
        for k in sets:
            seen.update(canonical("c", *r[:2]) for r in read(d / f"c-{k}.gz"))
    return seen


def receipt(tag, t):
    elapsed = cpu() - t
    if not (out / f"{tag}-cpu.json").exists():
        put(out / f"{tag}-cpu.json", elapsed)
    print(tag, round(elapsed, 3), flush=True)


class Sampler:
    def __init__(self, seen):
        self.seen = seen
        self.block = work / "block"
        self.block.write_text(pairs(sorted(seen)))

    def sample(self, task, key, n, seed):
        dest = work / "visits"
        raw = run(task, key, seed, n, self.block, dest)
        rows = []
        for line in raw.splitlines():
            a, b, h, *tail = line.split(" ", 3)
            row = [int(a), int(b), h]
            if task == "train":
                x, y, t = tail[0].split(" ", 2)
                f, z = t.split("] [")
                row.extend([int(x), int(y), json.loads(f + "]"), json.loads("[" + z)])
            rows.append(row)
        assert len(rows) == n
        visits = [tuple(map(int, r.split())) for r in dest.read_text().splitlines()]
        assert not self.seen.intersection(visits)
        self.seen.update(visits)
        with self.block.open("a") as f:
            f.write(pairs(visits))
        return rows, visits
