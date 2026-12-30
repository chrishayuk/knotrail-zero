"""Select by private match results before opening another test panel."""

import random
import sys
from pathlib import Path

from curriculum import out, methods, work, read, put, source, sha, samples

sys.path.insert(0, str(Path(__file__).resolve().parent))

from qualify import panels, play
from report import games

dev = out / "private"
test = out / "fresh"


def roster(h):
    return {
        "entry": source(h)["hist"][-1]["terms"],
        **{m: read(out / f"{m}-{h}.gz")[-1]["fit"]["after"]["terms"] for m in methods},
    }


def pick(h, folder=dev, seed=93030000):
    scores = games(h, folder)
    losses = {
        m: sum(
            r["fit"]["initial_loss"] - r["fit"]["after"]["loss"]
            for r in read(out / f"{m}-{h}.gz")
        )
        for m in methods
    }
    order = random.Random(seed + h).sample(methods, len(methods))
    winner = max(order, key=scores.get)
    return dict(
        scores=scores,
        losses=losses,
        pick=winner,
        private=max(order, key=losses.get),
        veto=winner if scores[winner] > scores["entry"] else "entry",
    )


if __name__ == "__main__":
    dev.mkdir(exist_ok=True)
    seen = panels()
    records = []
    costs = []
    for h in range(12):
        rows = samples(False, 16, 93001000 + h, seen)
        put(dev / f"o-{h}.gz", rows)
        f = work / f"dev-{h}.json"
        if not f.exists():
            put(
                f, play(h, roster(h), dev, rows, ["entry", *methods], 93010000 + 32 * h)
            )
        costs.append(read(f))
        records.append(pick(h))
        print(h, records[-1]["pick"], flush=True)
    if not (dev / "cpu.json").exists():
        put(dev / "cpu.json", costs)
    put(dev / "selection.json", records)
    put(
        dev / "lock.json",
        {
            f.name: sha(f.read_bytes())
            for f in [*dev.glob("*.gz"), dev / "selection.json"]
        },
    )
