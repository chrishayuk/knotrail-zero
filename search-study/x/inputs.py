"""Matched legal positions, no assessment supplied to acquisition."""

import sys
from pathlib import Path
import tempfile

sys.path.insert(0, "search-study/ix")
from choose_outcomes import out as ix
from curriculum import (
    read,
    put,
    sha,
    identity as identity,
    samples,
    source,
    invoke,
    panel_models,
    write_panel,
    cpu,
)
from qualify import key, previous
from data import pack as pack, table_raw as table_raw
from panel import apply as apply, options
from replay import board

out = Path("search-study/x/results")
lab = Path("work/x")
out.mkdir(exist_ok=True, parents=True)
lab.mkdir(exist_ok=True, parents=True)
arms = ["always", "predict", "behaviour", "cautious", "defer"]
stages = ["entry", *arms]


def used():
    seen = previous()
    for f in [*ix.rglob("o-*.gz"), *ix.rglob("end.json.gz"), ix / "ordinary.gz"]:
        for _, a, b in read(f):
            seen.add(key(a, b))
    for h in range(12):
        for m in (
            "self",
            "random",
            "uniform",
            "mix",
            "novelty",
            "challenge",
            "dispute",
            "learned",
        ):
            for r in read(ix / f"{m}-{h}.gz"):
                for seq in r["records"]:
                    for v in seq:
                        seen.add(key(*v[1:3]))
    return seen


def teach(h, panel, seed, rows):
    raw = invoke(panel, "teach", [(a, b, seed, k) for k, (_, a, b) in enumerate(rows)])
    result = []
    for i, (line, root) in enumerate(zip(raw.splitlines(), rows, strict=True)):
        visits = list(map(int, line.split()))
        assert sum(visits[1::2]) == 63 and visits[::2] == options(*board(root))
        result.append(visits)
    return result


def reserve(f, seen):
    for r in read(f):
        for _, a, b in r["examples"] + r["private"]:
            k = key(a, b)
            assert k not in seen
            seen.add(k)


def generate(h, seen, shift=0):
    rows = []
    with tempfile.TemporaryDirectory(dir=lab) as d:
        f = Path(d) / "panel"
        write_panel(h + 1, panel_models(h, source(h)["hist"][-1]["terms"]), f)
        for j in range(10):
            offset = shift + 100 * h + j
            examples = samples(False, 192, 101000000 + offset, seen)
            private = samples(False, 32, 102000000 + offset, seen)
            labels = teach(h, f, 104000000 + offset, examples)
            rows.append(dict(examples=examples, private=private, labels=labels))
    return rows


if __name__ == "__main__":
    seen = used()
    print("earlier", len(seen), flush=True)
    for h in range(12):
        f = out / f"lesson-{h}.gz"
        start = cpu()
        if (lab / f"input-{h}.json").exists():
            reserve(f, seen)
        else:
            put(f, generate(h, seen))
            put(lab / f"input-{h}.json", cpu() - start)
        print(h, len(seen), flush=True)
    put(
        out / "input-lock.json",
        {f.name: sha(f.read_bytes()) for f in out.glob("lesson-*.gz")},
    )
