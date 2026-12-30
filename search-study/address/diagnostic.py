"""Exact answers are read only for diagnosis of frozen policies."""

from logbook import load, save, out, call, table
from fetch import Address, names, programs, evaluate, N, raw
import numpy as np
from collections import defaultdict
import sys
import gzip


def population(tag):
    boards = []
    ids = []
    for row in load(f"{tag}.gz"):
        x, y, i, *_ = row.split()
        boards.append((int(x), int(y)))
        ids.append(int(i))
    file = f"{tag}-values.gz"
    if not (out / file).exists():
        save(file, gzip.compress(call("inspect", raw(boards)), mtime=0))
    labels = []
    for row in load(file):
        v = list(map(int, row.split()))
        labels.append(dict(zip(v[::2], v[1::2], strict=True)))
    assert len(boards) == len(labels)
    return boards, ids, labels


def partitions(keys, good):
    groups = defaultdict(list)
    for idx, key in enumerate(keys):
        groups[key].append(idx)
    forced = []
    for block in groups.values():
        if len(block) > 1:
            correct = np.stack([good[i] for i in block])
            miss = len(block) - int(correct.sum(0).max())
            if miss:
                forced.append((block, miss))
    return groups, forced


def signals(batch, k):
    rules, w = programs(k)
    aug = [*rules]
    # Preserve locator hit/miss, but take the payload from one step away.
    exists = rules[4].copy()
    exists[:, 3] = N
    aug.append(exists)
    f = (
        evaluate(batch.data, np.vstack(aug))
        .reshape(len(batch.moves), len(aug), -1)
        .copy()
    )
    f[:, -1, :] = np.minimum(f[:, -1, :], f[:, 6, :])
    weights = np.vstack((w, w[4]))
    z = np.vstack((batch.base, batch.base + np.einsum("ijk,jk->ji", f, weights) / 64))
    assert np.allclose(z[:-1], batch.predictions(k))
    return f, z


def diagnose(tag):
    boards, ids, lab = population(tag)
    groups = []
    good = []
    full = []
    feature = []
    hist = []
    labels = names + ["adjacent_hit"]
    for start in range(0, len(boards), 2000):
        chunk = boards[start : start + 2000]
        batches = [Address(k, chunk) for k in range(3)]
        b = batches[0]
        sls = b.slices()
        strengths = np.column_stack([d.z for d in batches])
        for i, sl in enumerate(sls):
            key = (
                int((chunk[i][0] | chunk[i][1]).bit_count()),
                b.moves[sl].tobytes(),
                np.packbits(b.flags[sl]).tobytes(),
                strengths[sl].tobytes(),
            )
            groups.append(key)
            full.append(np.bitwise_count(b.field[i]).tobytes())
            ans = lab[start + i]
            assert list(ans) == b.moves[sl].tolist()
            values = np.array(list(ans.values()))
            good.append(values == values.max())
        actions = []
        extra = []
        for k, d in enumerate(batches):
            f, z = signals(d, k)
            extra.append(
                [tuple(x.tobytes() for x in f[sl].transpose(1, 0, 2)) for sl in sls]
            )
            actions.append(np.stack([np.argmax(z[:, sl], axis=1) for sl in sls]))
        hist.extend(np.stack(actions, axis=1))
        feature.extend(zip(*extra, strict=True))
    hist = np.array(hist)
    blocks, conflict = partitions(groups, good)
    subset = [i for group, _ in conflict for i in group]
    families = set(ids[i] for i in subset)
    print(
        tag,
        len(boards),
        len(blocks),
        len(conflict),
        len(subset),
        len(families),
        flush=True,
    )
    rows = []

    def capacities(k, name, items):
        _, left = partitions(items, [good[i] for i in subset])
        if name == "local":
            assert len(left) == len(conflict) and sum(e for _, e in left) == sum(
                e for _, e in conflict
            )
        rows.append(
            [
                tag,
                k,
                name,
                len(boards),
                len(set(ids)),
                len(blocks),
                len(conflict),
                len(subset),
                len(families),
                sum(e for _, e in conflict),
                len(left),
                sum(e for _, e in left),
            ]
        )

    capacities("-", "all_counts", [(groups[i], full[i]) for i in subset])
    for k in range(3):
        for j, name in enumerate(labels[1:]):
            capacities(k, name, [(groups[i], feature[i][k][j]) for i in subset])
    table(
        f"{tag}-capacity.csv",
        "panel history feature boards trajectories signatures conflicts involved origins min_errors remaining_groups remaining_errors",
        rows,
    )
    decisions = []
    for i in range(len(boards)):
        lookup = np.array(list(lab[i].values()))
        decisions.append(lookup[hist[i]])
    decisions = np.array(decisions)
    opt = np.array([max(v.values()) for v in lab])
    result = []
    for pool, ind in [
        ("all", np.arange(len(boards))),
        ("conflict", np.array(subset, dtype=int)),
    ]:
        for a, c in [
            *((j, 0) for j in range(len(labels))),
            (5, 3),
            (5, 7),
            (5, 9),
            (6, 8),
        ]:
            u = decisions[ind, :, a]
            v = decisions[ind, :, c]
            result.append(
                [
                    tag,
                    pool,
                    labels[a],
                    labels[c],
                    u.size,
                    int((u == opt[ind, None]).sum()),
                    int((hist[ind, :, a] != hist[ind, :, c]).sum()),
                    int((u > v).sum()),
                    int((u < v).sum()),
                ]
            )
    table(
        f"{tag}-actions.csv",
        "panel population arm baseline fits optimal changed better worse",
        result,
    )
    table(
        f"{tag}-conflicts.csv",
        "group row origin optimal_moves",
        [
            [c, i, ids[i], " ".join(str(m) for m, v in lab[i].items() if v == opt[i])]
            for c, (block, _) in enumerate(conflict)
            for i in block
        ],
    )


if __name__ == "__main__":
    for f in ["ordinary", "families"]:
        diagnose(f"{sys.argv[1]}-{f}")
