"""Audit the learned DAG and compile an exact, sparse archive. No external answers."""

from collections import Counter
import csv
from io import StringIO
import numpy as np
from privileged_data import save, digest
from represent_data import root, lab

arms = ("additive", "local", "whole", "separated", "recursive", "columns")
sizes = (32, 128, 512, 1024)
obs = 286
dtype = np.dtype([("refs", "<u2", 4), ("leaves", "<f4", 256)])
assert dtype.itemsize == 1032


def path(arm, n):
    return lab / f"{arm}-{n}.tables"


def table(name, header, rows):
    f = StringIO()
    w = csv.writer(f, lineterminator="\n")
    w.writerow(header.split())
    w.writerows(rows)
    save(root / f"{name}.csv", f.getvalue())


def rows(arm, n):
    return np.fromfile(path(arm, n), dtype=dtype)


def counts(t):
    return Counter(int(r) - obs for row in t for r in row["refs"] if r >= obs)


def hub(t):
    freq = counts(t)
    return min(freq, key=lambda k: (-freq[k], k))


def pack(t):
    # Factor out constant zeros. Repeat four-entry score blocks by reference
    # whenever their bit patterns match. Select a codec per table including tag.
    out = bytearray()
    for r in t:
        out.extend(r["refs"].tobytes())
        x = r["leaves"].view("<u4")
        nz = x != 0
        sparse = np.packbits(nz).tobytes() + x[nz].tobytes()
        shared, indices = np.unique(x.reshape(64, 4), axis=0, return_inverse=True)
        blocks = (
            bytes([len(shared)]) + indices.astype("u1").tobytes() + shared.tobytes()
        )
        encodings = [x.tobytes(), sparse, blocks]
        kind = min(range(3), key=lambda k: len(encodings[k]))
        out.append(kind)
        out.extend(encodings[kind])
    return bytes(out)


def unpack(data):
    pos = 0

    def get(n):
        nonlocal pos
        pos += n
        return data[pos - n : pos]

    output = bytearray()
    while pos < len(data):
        output.extend(get(8))
        mode = get(1)[0]
        if mode == 0:
            output.extend(get(1024))
        elif mode == 1:
            mask = np.unpackbits(np.frombuffer(get(32), np.uint8)).astype(bool)
            x = np.zeros(256, "<u4")
            x[mask] = np.frombuffer(get(4 * int(mask.sum())), "<u4")
            output.extend(x.tobytes())
        else:
            assert mode == 2
            length = get(1)[0]
            index = np.frombuffer(get(64), np.uint8)
            blocks = np.frombuffer(get(length * 16), "<u4").reshape(-1, 4)
            output.extend(blocks[index].tobytes())
    assert pos == len(data)
    return bytes(output)


def audit(arm, n):
    t = rows(arm, n)
    assert len(t) == 256 and np.isfinite(t["leaves"]).all()
    freq = counts(t)
    levels = []
    edges = []
    for i, row in enumerate(t):
        refs = list(map(int, row["refs"]))
        assert len(set(refs)) == 4 and max(refs) < obs + i
        if arm != "recursive":
            assert max(refs) < obs
        xy = [(r % 13 - 6, (r % 143) // 13 - 5) for r in refs if r < obs]
        if arm == "local":
            assert max(abs(z) for pair in xy for z in pair) <= 3
        if arm == "separated":
            assert max(abs(a - b) for a, b in zip(*xy[:2], strict=True)) >= 4
        levels.append(1 + max([levels[r - obs] for r in refs if r >= obs], default=0))
        edges.append([i, levels[i], freq[i], *refs, np.count_nonzero(row["leaves"])])
    if n == 1024 and arm == "recursive":
        table("graph", "id depth readers input0 input1 input2 input3 nonzero", edges)
    encoded = pack(t)
    assert unpack(encoded) == path(arm, n).read_bytes()
    (lab / f"{arm}-{n}.packed").write_bytes(encoded)
    return [
        arm,
        n,
        t.nbytes,
        len(encoded),
        np.count_nonzero(t["leaves"]),
        sum(freq.values()),
        len(freq),
        sum(c >= 2 for c in freq.values()),
        max(freq.values(), default=0),
        max(levels),
    ]


if __name__ == "__main__":
    models = [
        (arm, n)
        for arm in arms
        for n in (sizes if arm in ("whole", "recursive") else (1024,))
    ]
    result = [audit(*pair) for pair in models]
    table(
        "structure",
        "arm games_per_history raw_bytes archive_bytes nonzero links reused_sources multiple_readers max_readers depth",
        result,
    )
    paths = [path(*pair) for pair in models]
    save(root / "tables.sha256", "".join(f"{digest(p)}  {p}\n" for p in paths))
