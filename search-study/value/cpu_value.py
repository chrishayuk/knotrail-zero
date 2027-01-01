"""Incremental CPU. Charge the host and all child reader processes."""

from ledger import out
from judge import action, panel, model, context
from queries import Address, from_batch
from games import replay
from rounds import state
from score import Batch
from statistics import median
import resource
import time
import random
import csv
import sys
import numpy as np


def now():
    c = resource.getrusage(resource.RUSAGE_CHILDREN)
    return time.process_time() + c.ru_utime + c.ru_stime


def measure(k, boards):
    cfg = model("six", k)
    q = from_batch(Address(k, boards))
    votes, c, *_ = panel(q, cfg)
    names = [
        "frozen",
        "common",
        "local",
        "global",
        "random",
        "route",
        "prior",
        "decline",
        "compiled",
        "uncertain",
        "lottery",
    ]
    times = {a: [] for a in names}
    rng = random.Random(686700 + k)
    for rep in range(6):
        rng.shuffle(names)
        for name in names:
            t = now()
            if name == "frozen":
                result = Batch(k, boards)
            elif name == "common":
                result = from_batch(Address(k, boards))
            elif name == "compiled":
                # Executable distilled scorer alone, routing and prior removed.
                p = cfg["packs"][4]
                score = q.ask(p["rules"]) @ np.array(p["w"]) / 64 + context(
                    q, cfg["cuts"]
                ) @ np.array(p["bias"])
                result = score > p["cut"]
            else:
                result = action(q, cfg, name)
            elapsed = 1e6 * (now() - t) / len(boards)
            if name in c:
                assert np.array_equal(votes[name], result)
            if rep:
                times[name].append(elapsed)
            del result
    for name, x in times.items():
        yield [
            k,
            name,
            len(boards),
            int((c[name] >= 0).sum()) if name in c else 0,
            round(median(x), 4),
            *(round(v, 4) for v in x),
        ]


if __name__ == "__main__":
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow("fit policy n reads median_us t1 t2 t3 t4 t5".split())
    boards = []
    for path in (out / "paths.txt").read_text().splitlines():
        b, s = replay(8, [-1 if m == 64 else m for m in bytes.fromhex(path)])
        boards.append(state(b, s))
    for k in range(3):
        w.writerows(measure(k, boards))
