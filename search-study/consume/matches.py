"""Frozen search-free decisions. Paired UCT 100 games on new openings."""

from shared_v import res, study, prev, store, table, interval, digest
from fast import names, export, call
from lessons import rows
import sys
import random
import gzip
import json
import numpy as np

sys.path.insert(0, str(study.parent / "twin"))
from ocup import (
    exclude,
    sym,
    searches,
    value,
    options,
    state,
    apply,
    engine as engine,
    policy as policy,
)
from games import replay, initial
from compare import check


def sealed():
    hashes = {
        f.name: digest(f)
        for k in range(6)
        for f in [res / f"learning-{k}.json", res / f"learning-{k}.txt"]
    }
    assert (res / "parity.csv").exists()
    store("frozen.json", json.dumps(hashes, sort_keys=True) + "\n")


def openings():
    p = res / "openings.txt"
    if p.exists():
        return [bytes.fromhex(x) for x in p.read_text().splitlines()]
    seen = exclude()
    for f in [
        prev / "openings.txt",
        study.parent / "twin/results/ot-starts.txt",
        value.out / "starts.txt",
        value.previous.out / "starts.txt",
        value.archive.out / "starts.txt",
        value.archive.here / "excluded.txt",
        *(value.archive.prior.out / f"{a}.txt" for a in ("openings", "repeat")),
    ]:
        for line in f.read_text().splitlines():
            seen.add(sym(*state(replay(8, bytes.fromhex(line))[0], 1)))
    for k in range(6):
        for line in rows(k):
            a, b = map(int, line.split()[2:4])
            if (a | b).bit_count() in (20, 28):
                seen.add(sym(a, b))
    paths = []
    for group in range(4):
        rng = random.Random(785300 + group)
        active = [(initial(8), []) for _ in range(88)]
        for t in range(16 + 8 * (group % 2)):
            s = (-1) ** t
            active = [(b, path) for b, path in active if options(b, s)]
            req = [
                (*state(b, s), 785500 + 128 * group + i, t, 30)
                for i, (b, _) in enumerate(active)
            ]
            choices = searches(req) if group % 2 and t >= 6 else {}
            for (b, path), q in zip(active, req, strict=True):
                a = choices.get(q, rng.choice(options(b, s)))
                apply(b, s, a)
                path.append(a)
        for b, path in active:
            key = sym(*state(b, 1))
            if key in seen or not options(b, 1):
                continue
            seen.add(key)
            paths.append(bytes(path))
            if len(paths) == 64 * (group + 1):
                break
        assert len(paths) == 64 * (group + 1)
    store("openings.txt", "".join(path.hex() + "\n" for path in paths))
    return paths


def records(roots, k):
    req = []
    for i, p in enumerate(roots):
        a, b = state(replay(8, p)[0], 1)
        for seat in (0, 1):
            req.append((a, b, seat, 787000 + 256 * (k // 3) + i * 2 + seat, 100))
    return req


def collect(roots, k):
    data = []
    req = records(roots, k)
    for j in range(0, len(req), 32):
        file = f"games-{k}-{j // 32}.gz"
        if not (res / file).exists():
            export(k)
            batch = call(k, "match", req[j : j + 32])
            assert len(batch) == 32
            store(file, gzip.compress(("\n".join(batch) + "\n").encode(), mtime=0))
        for offset, line in enumerate(
            gzip.decompress((res / file).read_bytes()).decode().splitlines(), j
        ):
            values = {}
            result = []
            for seq in line.split():
                if seq not in values:
                    values[seq] = (
                        check(roots[offset // 2].hex() + seq, offset % 2, None) / 2
                    )
                result.append(values[seq])
            assert len(result) == len(names)
            data.append(result)
        print("verified", file, flush=True)
    return np.array(data).reshape(128, 2, len(names))


def summarize(tag, scores):
    out = []
    for label, lo, hi in [("all", 0, 128), ("random", 0, 64), ("uct-start", 64, 128)]:
        if lo >= scores.shape[1]:
            continue
        x = scores[:, lo:hi].mean(2)
        avg = x.mean(0)
        for i, key in enumerate(names):
            for r in [
                "parent",
                "ordinary",
                "repeat",
                "review",
                "witness",
                "sham",
                "drop305",
                "clear",
                "swap",
                "disable",
                "unmark-old",
            ]:
                d = x[:, :, i] - x[:, :, names.index(r)]
                out.append(
                    [
                        tag,
                        label,
                        key,
                        r,
                        x.shape[1],
                        *x[:, :, i].mean(1),
                        *interval(avg[:, i]),
                        *interval(d.mean(0)),
                        int((d > 0).sum()),
                        int((d < 0).sum()),
                    ]
                )
    return out


def write_report(file, rows):
    table(
        file,
        "cohort opening arm ref openings h0 h1 h2 score low high delta lower upper better_pairs worse_pairs",
        rows,
    )


if __name__ == "__main__":
    sealed()
    p = openings()
    result = []
    for a in (0, 1):
        data = np.stack(
            [collect(p[a * 128 : a * 128 + 128], k) for k in range(a * 3, a * 3 + 3)]
        )
        result.extend(summarize(a, data))
    write_report("uct.csv", result)
