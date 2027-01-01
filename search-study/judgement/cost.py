"""Hardware-dependent batched timings. Print afresh without rewriting evidence."""

from journal import lines
from score import Batch, names, fitted
from time import process_time_ns
from statistics import median
from collections import defaultdict
import numpy as np


def main():
    boards = [tuple(map(int, r.split())) for r in lines("competitive.boards.gz")][::6]
    costs = defaultdict(list)
    for k in range(3):
        b = Batch(k, boards)
        configs = fitted(k)
        for c in configs:
            b.logits(c)
        for offset in range(16):
            for i in np.roll(np.arange(4), offset):
                t = process_time_ns()
                for _ in range(10):
                    b.logits(configs[i])
                costs[names[i + 1]].append((process_time_ns() - t) / 10 / len(boards))
    for name, values in costs.items():
        print(
            name,
            len(boards),
            len(values),
            round(median(values), 1),
            "ns per position, readout only",
        )


if __name__ == "__main__":
    main()
