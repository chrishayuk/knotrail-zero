"""Prospective games after structural classification. Only the score contributions change."""

from matches import (
    sealed,
    sym,
    state,
    replay,
    check,
    options,
    initial,
    apply,
    searches,
    exclude,
    rows,
)
from shared_v import store, res, interval, table, digest
from fast import call, export
import random
import gzip
import json
import csv
import sys
import copy
import numpy as np


def positions(ladder=False, course=False, wide=False, plateau=False):
    f = res / (
        "plateau-starts.txt"
        if plateau
        else "wide-starts.txt"
        if wide
        else "course-starts.txt"
        if course
        else "new-starts.txt"
        if ladder
        else "functional-starts.txt"
    )
    if f.exists():
        return [bytes.fromhex(p) for p in f.read_text().splitlines()]
    seen = exclude()
    if plateau:
        assert wide and ladder
        for seq in positions(ladder=True, wide=True):
            seen.add(sym(*state(replay(8, seq)[0], 1)))
    if wide:
        assert ladder and not course
        for seq in positions(course=True) + positions(True):
            seen.add(sym(*state(replay(8, seq)[0], 1)))
    if course:
        for seq in positions(True):
            seen.add(sym(*state(replay(8, seq)[0], 1)))
    if ladder or course:
        for seq in positions():
            seen.add(sym(*state(replay(8, seq)[0], 1)))
    for src in ["openings", "larger", "strong-starts", "single-starts"]:
        for p in (res / f"{src}.txt").read_text().splitlines():
            seen.add(sym(*state(replay(8, bytes.fromhex(p))[0], 1)))
    for records in [
        *(rows(k) for k in range(6)),
        *(gzip.open(res / f"more-{k}.gz", "rt") for k in range(3)),
    ]:
        for line in records:
            a, b = map(int, line.split()[2:4])
            if (a | b).bit_count() in (20, 28):
                seen.add(sym(a, b))
    p = []
    for block in range(4 if plateau else 2 if ladder else 8):
        r = random.Random(
            (
                918000
                if plateau
                else 901000
                if wide
                else 880000
                if course
                else 862000
                if ladder
                else 835000
            )
            + block
        )
        active = [(initial(8), []) for _ in range(340)]
        for t in range(16 + 8 * (block % 2)):
            s = (-1) ** t
            active = [(b, path) for b, path in active if options(b, s)]
            queries = [
                (
                    *state(b, s),
                    (
                        918100
                        if plateau
                        else 901100
                        if wide
                        else 880100
                        if course
                        else 862100
                        if ladder
                        else 835100
                    )
                    + 350 * block
                    + i,
                    t,
                    30,
                )
                for i, (b, path) in enumerate(active)
            ]
            choices = searches(queries) if block % 2 and t >= 6 else {}
            for (b, path), q in zip(active, queries, strict=True):
                m = choices.get(q, r.choice(options(b, s)))
                apply(b, s, m)
                path.append(m)
        for b, path in active:
            key = sym(*state(b, 1))
            if key not in seen and options(b, 1):
                p.append(bytes(path))
                seen.add(key)
            if len(p) == (block + 1) * 256:
                break
        assert len(p) == (block + 1) * 256
    store(f.name, "".join(q.hex() + "\n" for q in p))
    return p


def setup(k):
    algebra = {
        int(r["term"]): r
        for r in csv.DictReader((res / "algebra.csv").open())
        if int(r["stream"]) == k
    }
    fits = json.loads((res / f"learning-{k}.json").read_text())
    chain = fits["promote"]
    used = {0: False}
    block = {
        name: [] for name in ["persistence", "complex", "deeper", "all", "aliases"]
    }
    for node, a, b, g, parent, _ in chain:
        used[node] = used[parent] or a % 6 >= 4 or b % 6 >= 4
        if g < 0:
            continue
        row = algebra[node]
        block["all"].append(node)
        if int(row["proportional_to"]):
            block["aliases"].append(node)
            continue
        if int(row["distinct_gates"]) >= 1:
            block["complex"].append(node)
            if used[node]:
                block["persistence"].append(node)
        if int(row["distinct_gates"]) >= 2:
            block["deeper"].append(node)
    data = {"full": chain}
    layout = [(5, "full")]
    for label, ids in block.items():
        changed = copy.deepcopy(chain)
        for t in changed:
            if t[0] in ids:
                t[5] = 0
        data[label] = changed
        layout.append((5, label))
    for typ, name in [(3, "review"), (6, "sham"), (2, "repeat"), (1, "ordinary")]:
        layout.append((typ, name))
        data[name] = fits[name]
    export(k, data, "ablate", layout)
    store(f"members-{k}.json", json.dumps(block, sort_keys=True) + "\n")
    return [n for _, n in layout]


def resume(k):
    from catalog import setup as install

    for f, pin in json.loads((res / "restart-lock.json").read_text()).items():
        assert digest(res / f) == pin
    m = install(k)
    m.update(json.loads((res / f"resumed-{k}.json").read_text()))
    layout = [
        (63, "start"),
        (67, "compact"),
        (67, "offline"),
        (67, "later"),
        (3, "old"),
        (2, "repeat"),
        (61, "site"),
        (1, "ordinary"),
        (63, "chain-reuse"),
        (63, "chain-sham"),
    ]
    m["compact"] = m["start"]
    export(k, m, "stages", layout)
    return [n for _, n in layout]


def curriculum(k):
    from catalog import setup as install

    for f, pin in json.loads((res / "course-lock.json").read_text()).items():
        assert digest(res / f) == pin
    install(k)
    models = json.loads((res / f"course-{k}.json").read_text())
    order = [
        "start",
        "offline",
        "offline12",
        "half96",
        "half192",
        "full96",
        "full192",
        "early6",
        "early12",
    ]
    export(k, models, "lesson", [(67, arm) for arm in order])
    return order


def panel(prefix, k, paths, labels):
    scores = []
    diffs = []
    for j in range(32):
        tag = f"{prefix}-{k}-{j}.gz"
        if not (res / tag).exists():
            assert "play" in sys.argv
            req = [
                (
                    *state(replay(8, paths[i])[0], 1),
                    seat,
                    (883000 if prefix == "lesson" else 841000) + 2 * i + seat,
                    100,
                )
                for i in range(j * 64, j * 64 + 64)
                for seat in (0, 1)
            ]
            data = call(k, "match", req, prefix)
            assert len(data) == 128
            store(tag, gzip.compress(("\n".join(data) + "\n").encode(), mtime=0))
        for i, line in enumerate(gzip.open(res / tag, "rt")):
            p = paths[j * 64 + i // 2]
            seq = line.split()
            assert len(seq) == len(labels)
            if prefix == "stages":
                assert seq[0] == seq[1]
            out = {path: check(p.hex() + path, i % 2, None) / 2 for path in set(seq)}
            scores.append([out[s] for s in seq])
            diffs.append([s != seq[0] for s in seq])
        print(prefix, k, j, flush=True)
    return np.array(scores).reshape(2048, 2, -1).mean(1), np.array(diffs).reshape(
        2048, 2, -1
    ).sum(1)


def run(prefix):
    sealed()
    paths = positions(course=prefix == "lesson")
    scores = []
    diffs = []
    for k in range(6 if prefix == "ablate" else 3):
        labels = {"ablate": setup, "stages": resume, "lesson": curriculum}[prefix](k)
        x, d = panel(prefix, k, paths, labels)
        scores.append(x)
        diffs.append(d)
    report = []
    for tag, idx in [
        ("all", np.ones(2048, bool)),
        ("random", np.arange(2048) // 256 % 2 == 0),
        ("uct", np.arange(2048) // 256 % 2 == 1),
    ]:
        a = np.stack(scores)[:, idx]
        b = np.stack(diffs)[:, idx]
        for j, arm in enumerate(labels):
            for h, ref in enumerate(labels):
                v = a[:, :, j] - a[:, :, h]
                report.append(
                    [
                        tag,
                        arm,
                        ref,
                        v.shape[1],
                        int(b[:, :, j].sum()),
                        *interval(a[:, :, j].mean(0)),
                        *interval(v.mean(0)),
                        *v.mean(1),
                    ]
                )
    table(
        prefix + ".csv",
        "family arm ref starts paths_changed score low high delta lower upper "
        + " ".join(f"h{k}" for k in range(len(scores))),
        report,
    )


if __name__ == "__main__":
    run(sys.argv[1])
