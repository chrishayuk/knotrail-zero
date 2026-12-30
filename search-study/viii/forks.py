"""Reconstruct the VII Knotrail repository, then fork it before parent assignment."""

from pathlib import Path
import sys
import shutil
import tempfile
import gzip

sys.path.insert(0, "search-study/vii/transfer")
from fit import (
    dest as prev,
    lab as native,
    read,
    put,
    sha,
    section,
    priorities,
    initialise,
    parse,
    tool,
)
from promote import route
from economy import material
from data import freeze

lab = Path("work/viii")
dest = Path("search-study/viii/results")
for p in [lab, dest]:
    p.mkdir(exist_ok=True, parents=True)


def state(snap):
    return {
        k: v for k, v in snap.items() if k not in ("offer", "trials", "selected", "n")
    }


def source(h):
    f = prev / f"r-{h}-future.gz"
    assert sha(f.read_bytes()) == read(prev / "r-lock.json")[f.name]
    return read(f)


def parents(h):
    seq = source(h)["hist"]
    indices = []
    for snap in seq[2:]:
        if snap["selected"] != 99:
            indices.extend(g for a, b, g, w in reversed(snap["offer"]) if g >= 0)
    return list(dict.fromkeys(indices))


class Repo:
    def __init__(self, d):
        self.d = Path(d)
        shutil.copy2(native / "learn", self.d / "learn")
        self.file = self.d / "state"
        self.cost = []

    def call(self, cmd, *args):
        raw, use = tool(self.d, cmd, "state", *args)
        self.cost.append([cmd, *use, self.file.stat().st_size])
        return raw

    def sense(self, cmd, *args):
        (row,) = parse(self.call(cmd, *args))
        return row

    def load(self, data):
        self.file.write_bytes(data)
        return self.sense("vi-show")

    def start(self, data):
        f = self.d / "input"
        f.write_bytes(data)
        self.call("vi-init", "P", "input")
        f.unlink()
        return self.sense("vi-show")

    def step(self, menu=None):
        if menu is not None:
            f = self.d / "edit"
            f.write_bytes(priorities(menu) + section(b""))
            before = self.sense("vi-edit", "edit")
            f.unlink()
        else:
            before = self.sense("vi-show")
        row = self.sense("vi-step", 1)
        assert row["terms"][: len(before["terms"])] == before["terms"]
        assert (
            row["loss"] <= before["loss"]
            and row["n"] == 64
            and len(row["offer"]) == 8
            and len(row["trials"]) == 3
        )
        return [before[k] for k in ("pin", "digest", "loss")], row


def suffix(r, h, first, cut=None):
    rows = []
    for stage in (1, 2, 3):
        menu = [
            (a, b, -1 if g == cut else g)
            for a, b, g in route(h, "future", stage, first)
        ]
        rows.append(r.step(menu))
    return rows


def run(h):
    data = source(h)
    seq = data["hist"]
    packet = initialise(
        material(36 + h, "A")[0], route(h, "future", 0, None), seq[0]["terms"]
    )
    assert sha(packet) == data["start"]
    with tempfile.TemporaryDirectory(dir=lab) as d:
        r = Repo(d)
        assert r.start(packet) == seq[0]
        assert r.step() == (data["before"][0], seq[1])
        checkpoint = r.file.read_bytes()
        baseline = suffix(r, h, seq[1])
        assert baseline == list(zip(data["before"][1:], seq[2:], strict=True))
        final = r.file.read_bytes()
        mark = len(r.cost)
        costs = {"original": r.cost[:]}
        counter = {}
        for i in parents(h):
            assert r.load(checkpoint) == state(seq[1])
            branch = suffix(r, h, seq[1], i)
            if h == 9 and i == 109:
                archive = read(prev / "cuts/9-future.gz")
                assert branch == list(
                    zip(archive["before"][1:], archive["hist"][2:], strict=True)
                )
                freeze(
                    dest / "without.knotrail.gz",
                    gzip.compress(r.file.read_bytes(), mtime=0),
                )
            counter[str(i)] = branch
            costs[str(i)] = r.cost[mark:]
            mark = len(r.cost)
        assert r.load(final) == state(seq[-1])
        assert r.load(checkpoint) == state(seq[1])
        assert suffix(r, h, seq[1]) == baseline
        assert r.sense("vi-show") == state(seq[-1])
        costs["restore"] = r.cost[mark:]
        if h == 9:
            for name, b in [("before", checkpoint), ("original", final)]:
                freeze(dest / f"{name}.knotrail.gz", gzip.compress(b, mtime=0))
        put(
            dest / f"fork-{h}.gz",
            dict(
                first=seq[1]["pin"],
                final=seq[-1]["pin"],
                replay=r.sense("vi-show")["pin"],
                parents=parents(h),
                branches=counter,
            ),
        )
        put(lab / f"cost-{h}.json", costs)
    print("verified", h, len(counter), flush=True)


if __name__ == "__main__":
    for h in [9] + [i for i in range(12) if i != 9]:
        if not (lab / f"cost-{h}.json").exists():
            run(h)
    if not (dest / "fork-cpu.gz").exists():
        put(dest / "fork-cpu.gz", [read(lab / f"cost-{h}.json") for h in range(12)])
