"""Process CPU for actual batched execution, including child processes."""

import evidence  # noqa: F401
from queries import Address, from_batch, models, key_for, decide
from score import Batch
from inspect_inquiry import sample
import resource
import time
import statistics
import random
import sys
import csv


def cpu():
    u = resource.getrusage(resource.RUSAGE_CHILDREN)
    return u.ru_utime + u.ru_stime + time.process_time()


def measure(k, boards):
    q = from_batch(Address(k, boards))
    fits = models("othello", k)

    def run(arm):
        if arm == "frozen":
            return Batch(k, boards)
        if arm == "common":
            return from_batch(Address(k, boards))
        return decide(q, fits[key_for(arm)], arm)

    seq = [
        "frozen",
        "common",
        "local",
        "global",
        "flip",
        "chain",
        "retrieve",
        "trust",
        "prior",
        "blind",
    ]
    samples = {a: [] for a in seq}
    rng = random.Random(683800 + k)
    for i in range(8):
        rng.shuffle(seq)
        for arm in seq:
            t = cpu()
            u = run(arm)
            duration = (cpu() - t) * 1e6 / len(boards)
            if i:
                samples[arm].append(duration)
            del u
    for arm, x in samples.items():
        yield [
            k,
            arm,
            len(boards),
            round(statistics.median(x), 4),
            *map(lambda v: round(v, 4), x),
        ]


if __name__ == "__main__":
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow("fit arm n median_us r1 r2 r3 r4 r5 r6 r7".split())
    boards = list(sample())
    for k in range(3):
        w.writerows(measure(k, boards))
