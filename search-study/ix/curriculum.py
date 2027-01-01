"""Observation provenance and offline native lessons. No external assessment input."""

import json
import random
import struct
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path


sys.path.insert(0, "search-study/viii")
from forks import read, put, sha, source, section, initialise, Repo, prev, dest as viii
from economy import home
from follow import cpu
from screen_parents import basis
from examine import write_panel, samples, state, batch
from data import pack, table_raw
from panel import options, apply, start

out = Path("search-study/ix/results")
work = Path("work/ix")
work.mkdir(exist_ok=True, parents=True)
out.mkdir(exist_ok=True, parents=True)
controls = "self random uniform mix novelty dispute challenge".split()
methods = controls + ["replay", "learned"]


def identity(x):
    return sha(json.dumps(x, sort_keys=True, separators=(",", ":")).encode())


def panel_models(h, current):
    return dict(
        current=current,
        entry=source(h)["hist"][-1]["terms"],
        flat=read(prev / f"r-{h}-flat.gz")["hist"][-1]["terms"],
        base=[],
    )


def invoke(panel, cmd, rows):
    body = "".join(" ".join(map(str, r)) + "\n" for r in rows)
    return subprocess.check_output(
        [work / "port/routes", panel, cmd], text=True, input=body
    )


def candidates(panel, h, j):
    seed = 91000000 + h * 100 + j
    roots = samples(False, 12, seed, set())
    for hh, jj, g, idx in read(out / "resample.json"):
        if (hh, jj) == (h, j):
            roots[g] = samples(False, 14 + 2 * idx, seed, set())[12 + g % 2 + 2 * idx]
    lines = invoke(
        panel, "paths", [(x, y, seed * 100 + g) for g, (_, x, y) in enumerate(roots)]
    )
    groups = []
    for g, chunk in enumerate(lines.split("end\n")[:-1]):
        rows = [list(map(int, s.split())) for s in chunk.splitlines()]
        assert len(rows) == 40, (h, j, g, len(rows))
        assert all(row[:2] == [k // 10, k % 10] for k, row in enumerate(rows))
        groups.append([[r[2:] for r in rows[i : i + 10]] for i in range(0, 40, 10)])
    assert len(groups) == 12
    return [path for path, _, _ in roots], groups


def describe(path, counts):
    keys = Counter(r[8] for r in path)
    fresh = sum(n / (1 + counts[k]) for k, n in keys.items())
    dissent = sum(len(set(r[3:6])) > 1 for r in path)
    challenge = sum(r[3] == r[4] == r[5] != r[7] for r in path)
    return [
        round(fresh, 8),
        dissent,
        challenge,
        len(keys),
        sum(r[3] != r[6] for r in path),
        sum(r[3] != r[7] for r in path),
        sum(r[9] for r in path),
        sum(r[0] != r[3] for r in path),
        sum(k.bit_count() * n for k, n in keys.items()),
    ]


def select(h, j, mode, groups, counts, params):
    rng = random.Random(91200000 + 100 * h + j)
    decisions = []
    for g, group in enumerate(groups):
        x = [describe(path, counts) for path in group]
        order = rng.sample(range(4), 4)
        scores = None
        if mode == "learned":
            scores = [
                sum(a * b for a, b in zip(row, params["coef"], strict=True))
                + params["offset"]
                for row in x
            ]
        elif mode in ("novelty", "dispute", "challenge"):
            scores = [row[("novelty", "dispute", "challenge").index(mode)] for row in x]
        choice = (
            max(order, key=lambda i: scores[i])
            if scores is not None
            else {
                "self": 0,
                "random": 1,
                "uniform": order[0],
                "mix": 2 * (g % 2 ^ (g // 2) % 2),
            }[mode]
        )
        counts.update(r[8] for r in group[choice])
        decisions.append(dict(choice=choice, x=x, score=scores))
    return decisions


def stream(h, j, panel, groups, decisions):
    chosen = [group[d["choice"]] for group, d in zip(groups, decisions, strict=True)]
    rows = [
        (r[1], r[2], (91000000 + 100 * h + j) * 100 + g, k)
        for g, path in enumerate(chosen)
        for k, r in enumerate(path)
    ]
    answers = invoke(panel, "teach", rows).splitlines()
    assert len(answers) == 120
    return [
        [
            r[:3] + list(map(int, answers[g * 10 + k].split()))
            for k, r in enumerate(path)
        ]
        for g, path in enumerate(chosen)
    ]


def validate(paths, records):
    for path, seq in zip(paths, records, strict=True):
        b = start()
        t = 0
        for m in bytes.fromhex(path):
            apply(b, "BW"[t % 2], m)
            t += 1
        assert len(seq) == 10
        for m, x, y, *v in seq:
            if not options(b, "BW"[t % 2]):
                apply(b, "BW"[t % 2], 64)
                t += 1
            side = "BW"[t % 2]
            assert (
                state(b, side) == (x, y)
                and options(b, side) == v[::2]
                and sum(v[1::2]) == 63
            )
            apply(b, side, m)
            t += 1


def lesson(h, j, terms, stream, private):
    lines = [
        " ".join(map(str, [g, k, *r[1:]])).encode()
        for g, game in enumerate(stream)
        for k, r in enumerate(game)
    ]
    seed = 91600000 + 100 * h + j
    base = pack(h + 1, lines + private) + b"".join(
        section(v)
        for v in (
            struct.pack("<I", len(lines)),
            struct.pack("<I", seed),
            table_raw(h + 1),
            b"",
            b"",
            b"",
        )
    )
    coords = [(a, b, -1) for a, b in random.Random(seed).sample(basis, 32)]
    raw = initialise(base, coords, terms)
    with tempfile.TemporaryDirectory(dir=work) as d:
        r = Repo(d)
        entry = r.start(raw)
        assert [t[1:4] + t[5:] for t in terms] == [
            t[1:4] + t[5:] for t in entry["terms"]
        ]
        before, after = r.step()
        assert (
            before[0] == entry["pin"]
            and r.sense("vi-show")["digest"] == after["digest"]
        )
        values, _ = batch(
            h,
            {"old": terms, "new": after["terms"]},
            "scores",
            [x.split()[2:4] for x in map(bytes.decode, lines + private)],
        )
        scores = [int(a) for line in values for a in line.split()[1:]]
        for index, snap in enumerate((entry, after)):
            data = scores[index::2]
            assert sha(struct.pack(f"<{len(data)}i", *data)) == snap["digest"]
        return (
            dict(
                observations=sha(base),
                initial_loss=entry["loss"],
                start=entry["pin"],
                after=after,
                actions=len(data),
            ),
            r.cost,
        )


def prepare(h, j, mode, terms, tip, counts, params):
    with tempfile.TemporaryDirectory(dir=work) as folder:
        file = Path(folder) / "panel"
        write_panel(h + 1, panel_models(h, terms), file)
        receipt = dict(
            recipient=tip,
            recipient_model=identity(terms),
            panel=sha(file.read_bytes()),
            history=h,
            lesson=j,
            method=mode,
        )
        if mode == "replay":
            f = viii / f"exchange/course-{h}.gz"
            assert sha(f.read_bytes()) == read(viii / "exchange/lock.json")[f.name]
            data = read(f)
            paths = [t[0] for t in data[j]["traces"]]
            evidence = [t[1] for t in data[j]["traces"]]
            generator = (
                data[j - 1]["fits"]["on"]["after"] if j else source(h)["hist"][-1]
            )
            receipt.update(
                kind="replay",
                archive=sha(f.read_bytes()),
                generator=generator["pin"],
                generator_model=identity(generator["terms"]),
                paths=paths,
            )
        else:
            paths, groups = candidates(file, h, j)
            decisions = select(h, j, mode, groups, counts, params)
            evidence = stream(h, j, file, groups, decisions)
            receipt.update(
                kind="generated",
                paths=paths,
                decisions=decisions,
                pool_hash=identity(groups),
                routes=[
                    [bytes(row[0] for row in path).hex() for path in group]
                    for group in groups
                ],
                fingerprints=[
                    [row[8] for row in group[d["choice"]]]
                    for group, d in zip(groups, decisions, strict=True)
                ],
            )
    validate(paths, evidence)
    receipt.update(evidence=identity(evidence), records=evidence)
    return receipt


def run(h, mode, params=None):
    hist = source(h)["hist"][-1]
    checks = (home / f"{36 + h}-check.txt").read_bytes().splitlines()
    counts = Counter()
    chained = []
    costs = []
    for j in range(10):
        t = cpu()
        receipt = prepare(h, j, mode, hist["terms"], hist["pin"], counts, params)
        collect = cpu() - t
        private = checks[j::10][:72]
        fit, usage = lesson(h, j, hist["terms"], receipt["records"], private)
        hist = fit["after"]
        receipt.update(
            fit=fit,
            qualification=sha(b"\n".join(private)),
            prior=identity(chained[-1]) if chained else None,
        )
        chained.append(receipt)
        costs.append(dict(collection=collect, total=cpu() - t, native=usage))
    put(out / f"{mode}-{h}.gz", chained)
    put(work / f"{mode}-{h}.json", costs)
    print(h, mode, flush=True)


if __name__ == "__main__":
    for h in range(12):
        for mode in controls + ["replay"]:
            if not (work / f"{mode}-{h}.json").exists():
                run(h, mode)
