"""Construct three shared addresses from donor selections and an unsupervised comparator."""

from data import read, snapshot, records, out, w, put
from examine import batch
import numpy as np
from collections import Counter
import resource
import time


def cpu():
    r = resource.getrusage(resource.RUSAGE_CHILDREN)
    return time.process_time() + r.ru_utime + r.ru_stime


def addresses():
    votes = Counter()
    for k in range(12):
        terms = read(snapshot(k, "source", 36))[-1]["terms"]
        votes.update(set((t[1], t[2]) for t in terms))
    return sorted(votes.items(), key=lambda r: (-r[1], r[0]))


def frequencies():
    # Count which columns distinguish options within each board.
    # Nothing from a label enters the input or the ranking.
    basis = {
        (i, j): [[1, i, j, -1, 0, 1]]
        for i in range(48)
        for j in range(i, 48)
        if i == j or i // 6 != j // 6
    }
    assert len(basis) == 1056
    # Avoid large text dumps. The native measuring tool returns counts directly.
    items = list(basis)
    hist = np.zeros(len(items), np.int64)
    totals = []
    for k in range(12):
        obs = [tuple(map(int, r.split()[2:4])) for r in records(k, "donor")]
        lines, spent = batch(k, {}, "varies", obs, k)
        assert len(lines) == 1
        values = list(map(int, lines[0].split()))
        assert len(values) == len(items) and max(values) <= len(obs)
        hist += values
        totals.append(len(obs))
    ranks = sorted(zip(items, map(int, hist)), key=lambda r: (-r[1], r[0]))
    return ranks, totals


if __name__ == "__main__":
    start = cpu()
    K = addresses()
    assert [(i, j) for (i, j), n in K if n >= 11] == [(3, 16), (1, 12), (2, 6)]
    fs, t = frequencies()
    d = dict(learned=K, frequency=fs, positions=t)
    put(out / "confirm/library.json.gz", d)
    put(
        w / "confirm/library-cost.json",
        dict(cpu=cpu() - start, positions=sum(t), columns=sum(t) * 1056),
    )
    print(K[:4], fs[:4], sum(t))
