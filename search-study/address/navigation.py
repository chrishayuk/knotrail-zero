"""Retrospective stronger control. Retain successful locator gates, freeze their destinations."""

from logbook import save, table
from fetch import Address, programs, evaluate
from acquire import training
from diagnostic import population
from lazy import rays
from trace_address import square
import numpy as np
import json
import sys


def routes(b, k):
    rules, w = programs(k)
    actual = evaluate(b.data, rules[4]).astype(float) / 64
    # A separate implementation explicitly steps down the direction.
    data = []
    for j, r in enumerate(rules[4]):
        _, g, loc, t, dirn, *_ = map(int, r)
        m = b.moves

        def active(term, site):
            return ((b.field[b.group, term] >> site.astype(np.uint64)) & 1).astype(bool)

        y, x = np.divmod(m, 8)
        dy, dx = rays[dirn]
        eligible = active(g, m)
        dest = np.full(len(m), 64)
        for d in range(1, 8):
            row = y + d * dy
            col = x + d * dx
            site = row * 8 + col
            mask = (
                eligible
                & (dest == 64)
                & (row >= 0)
                & (row < 8)
                & (col >= 0)
                & (col < 8)
                & active(loc, site)
            )
            dest[mask] = site[mask]
        assert np.array_equal(active(t, dest), actual[:, j])
        data.append(dest)
    return np.stack(data, axis=1), actual


def summary(panel):
    boards, ids, labels = population(panel + "-ordinary")
    telemetry = []
    examples = {}
    per = []
    for k in range(3):
        train, _ = training(k)
        target, _ = routes(train, k)
        mode = np.full((64, 24), 64)
        for m in range(64):
            for j, row in enumerate(target[train.moves == m].T):
                hist = np.bincount(row, minlength=65)[:64]
                if hist.any():
                    mode[m, j] = hist.argmax()
        del train, target
        b = Address(k, boards)
        real, values = routes(b, k)
        rules, w = programs(k)
        static = mode[b.moves]
        enabled = (real != 64) & (static != 64)
        delta = np.zeros_like(values)
        for j, term in enumerate(rules[4, :, 3]):
            old = (b.field[b.group, term] >> static[:, j].astype(np.uint64)) & 1
            delta[:, j] = enabled[:, j] * (values[:, j] - old) * w[4, j]
        v = b.base + np.einsum("ij,j->i", values, w[4])
        assert np.allclose(v, b.predictions(k)[5])
        z = v - delta.sum(1)
        slots = multi = reads = both = 0
        varied = set()
        for m in range(64):
            for j, row in enumerate(real[b.moves == m].T):
                sites, n = np.unique(row[row < 64], return_counts=True)
                if not len(sites):
                    continue
                slots += 1
                reads += int(n.sum())
                if len(sites) > 1:
                    varied.add((m, j))
                    multi += 1
                    both += int(n.sum())
                per.append([k, j, m, mode[m, j], len(sites), n.sum(), n.max()])
        flip = helped = harmed = 0
        for i, sl in enumerate(b.slices()):
            a = v[sl].argmax()
            d = z[sl].argmax()
            if a == d:
                continue
            flip += 1
            truth = np.array(list(labels[i].values()))
            gain = int(truth[a] - truth[d])
            helped += gain > 0
            harmed += gain < 0
            if not gain:
                continue
            for off, j in zip(*np.nonzero(delta[sl]), strict=True):
                idx = sl.start + off
                move = b.moves[idx]
                if (move, j) not in varied:
                    continue
                alt = v[sl].copy()
                alt[off] -= delta[idx, j]
                if alt.argmax() != d:
                    continue
                if (
                    min(
                        v[sl][a] - np.partition(v[sl], -2)[-2],
                        alt[d] - np.partition(alt, -2)[-2],
                    )
                    <= 1e-10
                ):
                    continue
                key = "help" if gain > 0 else "harm"
                other = np.flatnonzero(
                    (b.moves == move) & (real[:, j] == static[idx, j])
                )
                if not len(other):
                    continue
                rank = (abs(gain), abs(int(real[idx, j]) - int(static[idx, j])))
                if key in examples and rank <= examples[key][0]:
                    continue
                examples[key] = (
                    rank,
                    dict(
                        history=k,
                        row=i,
                        slot=int(j),
                        move=square(move),
                        observed=square(real[idx, j]),
                        training_mode=square(static[idx, j]),
                        alternative_row=int(b.group[other[0]]),
                        choice=square(b.moves[sl][a]),
                        frozen_destination_choice=square(b.moves[sl][d]),
                        wdl={square(m): t for m, t in labels[i].items()},
                        original_scores=v[sl].tolist(),
                        one_changed=alt.tolist(),
                    ),
                )
        telemetry.append(
            [
                k,
                slots,
                multi,
                reads,
                both,
                enabled.sum(),
                (enabled & (real != static)).sum(),
                (delta != 0).sum(),
                flip,
                helped,
                harmed,
            ]
        )
        print(telemetry[-1], flush=True)
    table(
        f"{panel}-modal.csv",
        "history keys multiple reads variable_reads eligible moved different_signal changed improved harmed",
        telemetry,
    )
    table(
        f"{panel}-addresses.csv", "history slot move mode distinct reads max_count", per
    )
    save(
        f"{panel}-navigation.json",
        json.dumps({key: v[1] for key, v in examples.items()}, indent=2) + "\n",
    )


if __name__ == "__main__":
    summary(sys.argv[1])
