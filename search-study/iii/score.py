"""Audit paired dispatch, native replacement and independent extra openings."""

import io
import csv
import math
import sys
import runpy
from statistics import median, mean
from controls import path, record

ref = runpy.run_path("scripts/cup-audit.py")
out = record / "controls"
native = record / "native"
starts = (out / "openings.txt").read_text().splitlines()
audit = "audit" in sys.argv


def table(name, header, rows):
    f = io.StringIO()
    w = csv.writer(f, lineterminator="\n")
    w.writerow(header.split())
    w.writerows(rows)
    if audit:
        assert (out / name).read_text() == f.getvalue()
    else:
        (out / name).write_text(f.getvalue())


def exact(values):
    higher = sum(x > 0 for x in values)
    lower = sum(x < 0 for x in values)
    n = higher + lower
    p = min(1, 2 * sum(math.comb(n, k) for k in range(min(higher, lower) + 1)) / 2**n)
    return [higher, lower, len(values) - n, round(p, 6)]


def summary(x):
    return ref["interval"](x) if len(x) > 1 else [x[0], "", ""]


rows = []
diffs = []


def analyse(label, transcript, ms, offset=0):
    p, c, t = ref["clock"](transcript, ms, starts, offset)
    scores = ref["score"](p)
    rows.append(
        [
            label,
            ms,
            len(scores),
            *[p.count(i) for i in (2, 1, 0)],
            *summary(scores),
            *[round(mean(a), 3) for a in t[::-1]],
            *[median(a) for a in c[::-1]],
            *exact([v - 50 for v in scores]),
        ]
    )
    return scores


def contrast(name, a, b):
    assert len(a) == len(b)
    dif = [x - y for x, y in zip(a, b, strict=True)]
    diffs.append(
        [
            name,
            len(dif),
            round(mean(a), 5),
            round(mean(b), 5),
            *summary(dif),
            *exact(dif),
        ]
    )


primary = {}
for arm in ["II", "uct"]:
    primary[arm] = analyse(arm, (out / f"t1000-{arm}.txt").read_text(), 1000)
contrast("primary", primary["II"], primary["uct"])
extra = {}
if not audit:
    end = next(
        (
            j
            for j in range(32, 48)
            if any(not path("t1000", j, a).exists() for a in primary)
        ),
        48,
    )
    for arm in primary:
        if end > 32:
            (out / f"extra-{arm}.txt").write_text(
                "".join(path("t1000", j, arm).read_text() for j in range(32, end))
            )
if (out / "extra-II.txt").exists():
    for arm in primary:
        extra[arm] = analyse(
            "extra_" + arm, (out / f"extra-{arm}.txt").read_text(), 1000, 64
        )
    contrast("extra", extra["II"], extra["uct"])
    contrast("combined", primary["II"] + extra["II"], primary["uct"] + extra["uct"])
    combo = []
    for arm in primary:
        x = primary[arm] + extra[arm]
        combo.append([arm, len(x), *summary(x), *exact([v - 50 for v in x])])
    table("combined.csv", "arm pairs pct lo hi above below tied p_sign", combo)
for ms in [25, 1000]:
    p = native / f"games-{ms}.txt"
    if not p.exists():
        continue
    score = analyse("native", p.read_text(), ms)
    other = native / f"games-uct-{ms}.txt"
    if other.exists():
        raw = analyse("native_uct", other.read_text(), ms)
        assert len(raw) <= len(score)
        contrast(f"native_II_vs_uct_{ms}", score[: len(raw)], raw)
    original = ref["score"](
        ref["clock"]((out / f"t{ms}-II.txt").read_text(), ms, starts)[0]
    )
    common = min(len(score), len(original))
    contrast(f"native_vs_python_{ms}", score[:common], original[:common])
table(
    "runtime.csv",
    "arm ms pairs W D L pct lo hi zero_us arena_us zero_median arena_median above below tied p_sign",
    rows,
)
table(
    "contrasts.csv",
    "comparison pairs first second diff lo hi above below tied p_sign",
    diffs,
)
