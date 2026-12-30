"""Every-defence tests after the curriculum experiment. No training imports this module."""

import gzip
import subprocess
import numpy as np
from evolution import build
from functional import curriculum, rows, sym
from external import position, generate, raw, value
from shared_v import work, res, store, table, interval


def unique():
    blocked = set()
    for lines in [
        *(rows(k) for k in range(6)),
        *(gzip.open(res / f"more-{k}.gz", "rt") for k in range(3)),
    ]:
        for line in lines:
            a, b = map(int, line.split()[2:4])
            if (a | b).bit_count() == 58:
                blocked.add(sym(a, b))
    for src in (
        "solved-random",
        "solved-shift",
        *(
            p.stem
            for tag in ("random", "shift")
            for p in res.glob(f"single-{tag}-*.gz")
        ),
    ):
        for row in gzip.open(res / f"{src}.gz", "rt"):
            blocked.add(sym(*position(row.split()[0])))
    for seed, shift in [(889021, False), (889022, True)]:
        for a, b, path in generate(seed, 2048, shift):
            key = sym(a, b)
            assert key not in blocked and position(path) == (a, b)
            blocked.add(key)
            yield a, b, path


def exact(line):
    v = list(map(int, line.split()))
    return dict(zip(v[::2], v[1::2], strict=True))


def main():
    labels = [curriculum(k) for k in range(3)]
    assert labels[0] == labels[1] == labels[2]
    order = labels[0]
    build()
    all_roots = list(unique())
    xy = [r[:2] for r in all_roots]
    truth = value.archive.call("inspect", raw(xy)).decode().splitlines()
    store(
        "course-end.gz",
        gzip.compress(
            "".join(
                f"{path} {ans}\n"
                for (_, _, path), ans in zip(all_roots, truth, strict=True)
            ).encode(),
            mtime=0,
        ),
    )
    best = np.array([max(exact(r).values()) for r in truth])
    refs = []
    for k in range(3):
        payload = "".join(f"{a} {b}\n" for a, b in xy).encode()
        out = subprocess.check_output(
            [work / "player/verify", str(k), "lesson"], input=payload
        )
        store(f"course-end-{k}.gz", gzip.compress(out, mtime=0))
        decisions = []
        for line, oracle in zip(out.decode().splitlines(), truth, strict=True):
            public, choices = line.split("|")
            scores = exact(public)
            assert scores == exact(oracle)
            t = list(map(int, choices.split()))
            assert len(t) == 2 * len(order)
            decisions.append(
                [(m, scores[m], w) for m, w in zip(t[::2], t[1::2], strict=True)]
            )
        refs.append(decisions)
        print("verified", k, flush=True)
    r = np.asarray(refs)
    summaries = []
    for panel, sl in [
        ("all", slice(None)),
        ("random", slice(2048)),
        ("shift", slice(2048, None)),
    ]:
        arm = r[:, sl]
        wins = arm[:, :, :, 2] == 1
        for i, model in enumerate(order):
            for j, base in enumerate(order):
                ok = arm[:, :, i, 1] == best[sl]
                prior = wins[:, :, j]
                after = wins[:, :, i]
                regained = (
                    (
                        wins[:, :, 0]
                        if base == "offline" and model == "full192"
                        else np.zeros_like(prior)
                    )
                    & ~prior
                    & after
                )
                summaries.append(
                    [
                        panel,
                        model,
                        base,
                        ok.size,
                        ok.sum(),
                        prior.sum(),
                        after.sum(),
                        (after & prior).sum(),
                        (after & ~prior).sum(),
                        (prior & ~after).sum(),
                        regained.sum()
                        if base == "offline" and model == "full192"
                        else "",
                        *interval((after * 1 - prior).mean(0)),
                    ]
                )
    table(
        "course-end.csv",
        "panel arm base roots optimal before wins retained gained lost recovered_from_start delta low high",
        summaries,
    )


if __name__ == "__main__":
    main()
