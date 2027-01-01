"""Recompute the main paired estimates directly from stored move streams."""

from common_acq import out, table
import numpy as np
import gzip
import json
import csv
import statistics
from math import sqrt


def panel(family):
    traces = json.loads(gzip.decompress((out / f"{family}-moves.gz").read_bytes()))
    values = []
    for row in gzip.open(out / f"{family}.gz", "rt"):
        v = list(map(int, row.split()[1:]))
        values.append(dict(zip(v[::2], v[1::2], strict=True)))

    def grade(tag, wave):
        m = [bytes.fromhex(traces[f"{k}-{tag}-{wave}"]) for k in range(3)]
        return np.array(
            [
                [
                    int(v[a] == max(v.values()))
                    for a, v in zip(moves, values, strict=True)
                ]
                for moves in m
            ],
            dtype=np.int8,
        )

    ref = grade("Direct", 0)
    assert np.array_equal(grade("promote", 0), ref)
    rows = []
    for tag in (
        "promote",
        "flat",
        "atomic",
        "uniform",
        "discard",
        "graph-promote",
        "graph-reuse",
    ):
        s = grade(tag, 12)
        changed = sum(
            a != b
            for k in range(3)
            for a, b in zip(
                bytes.fromhex(traces[f"{k}-{tag}-12"]),
                bytes.fromhex(traces[f"{k}-Direct-0"]),
                strict=True,
            )
        )
        d = (s - ref).mean(0)
        avg = d.mean()
        radius = 1.96 * d.std(ddof=1) / sqrt(d.size)
        rows.append(
            [
                family,
                tag,
                ref.size,
                ref.sum(),
                s.sum(),
                changed,
                (s > ref).sum(),
                (s < ref).sum(),
                *(round(float(x) * 100, 4) for x in (avg, avg - radius, avg + radius)),
            ]
        )
    return rows


def repeats():
    rows = list(csv.DictReader((out / "endgames.csv").open()))
    for family in ("fresh", "shift"):
        base = next(
            int(r["correct"])
            for r in rows
            if r["family"] == family and r["arm"] == "Direct"
        )
        for arm in ("promote", "flat", "uniform"):
            by_seed = [
                int(r["correct"]) - base
                for r in rows
                if r["family"] == family
                and r["arm"].split("-")[0].isdigit()
                and r["arm"].endswith("-" + arm)
            ]
            if by_seed:
                yield [
                    family,
                    arm,
                    len(by_seed),
                    min(by_seed),
                    statistics.median(by_seed),
                    max(by_seed),
                    sum(d > 0 for d in by_seed),
                    sum(d < 0 for d in by_seed),
                ]


if __name__ == "__main__":
    table(
        "paired.csv",
        "panel method assignments original final changes improved damaged pp lower upper",
        panel("fresh") + panel("shift"),
    )
    table(
        "sensitivity.csv",
        "panel method restarts min median max up down",
        list(repeats()),
    )
